package expo.modules.pdftextengine

import com.tom_roush.pdfbox.contentstream.PDFStreamEngine
import com.tom_roush.pdfbox.cos.COSArray
import com.tom_roush.pdfbox.cos.COSBase
import com.tom_roush.pdfbox.cos.COSFloat
import com.tom_roush.pdfbox.cos.COSNumber
import com.tom_roush.pdfbox.cos.COSString
import com.tom_roush.pdfbox.contentstream.operator.Operator
import com.tom_roush.pdfbox.pdfparser.PDFStreamParser
import com.tom_roush.pdfbox.pdfwriter.ContentStreamWriter
import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.pdmodel.PDPage
import com.tom_roush.pdfbox.pdmodel.PDResources
import com.tom_roush.pdfbox.pdmodel.graphics.form.PDFormXObject
import com.tom_roush.pdfbox.pdmodel.font.PDFont
import com.tom_roush.pdfbox.pdmodel.graphics.state.PDTextState
import com.tom_roush.pdfbox.util.Matrix
import com.tom_roush.pdfbox.util.Vector
import java.io.ByteArrayInputStream
import java.io.File
import java.util.Locale
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/**
 * In-place PDF text editing based on PDFBox's content-stream execution engine.
 *
 * Unlike a text search over raw COSStrings, this engine records each decoded glyph
 * while PDFBox executes the page. Every glyph is tied to the exact stream, operator,
 * operand, array element and encoded byte range that produced it. This works across
 * multiple Tj/TJ fragments and inside a single-use Form XObject.
 *
 * Edits are intentionally limited to a single horizontal line with a consistent text
 * style. Unsupported structures are rejected instead of being covered with a white
 * rectangle or rewritten using an unrelated standard font.
 */
internal object PdfInlineTextEngine {
  private data class StreamFrame(
    val owner: Any,
    var nextOperatorIndex: Int = 0
  )

  private data class OperationFrame(
    val stream: StreamFrame,
    val index: Int,
    val name: String,
    val arguments: List<COSBase>
  )

  private data class TextSource(
    val owner: Any,
    val operatorIndex: Int,
    val operandIndex: Int,
    val arrayElementIndex: Int?
  )

  private data class GlyphRecord(
    val sequence: Int,
    val unicode: String?,
    val source: TextSource,
    val byteStart: Int,
    val byteEnd: Int,
    val font: PDFont,
    val fontName: String,
    val fontSize: Float,
    val horizontalScaling: Float,
    val characterSpacing: Float,
    val wordSpacing: Float,
    val renderingMode: String,
    val colorKey: String,
    val advance: Float,
    val left: Float,
    val top: Float,
    val right: Float,
    val bottom: Float,
    val horizontal: Boolean
  )

  private data class SourceKey(
    val owner: Any,
    val operatorIndex: Int,
    val operandIndex: Int,
    val arrayElementIndex: Int?
  )

  private data class EditRange(
    val start: Int,
    val end: Int,
    val glyphs: List<GlyphRecord>
  )

  private data class OperandChange(
    val operandIndex: Int,
    val arrayElementIndex: Int?,
    val originalBytes: ByteArray,
    val ranges: List<EditRange>
  )

  private data class StreamChanges(
    val owner: Any,
    val byOperator: Map<Int, List<OperandChange>>
  )

  private class GlyphTraceEngine : PDFStreamEngine() {
    val glyphs = mutableListOf<GlyphRecord>()
    val formVisits = mutableMapOf<Any, Int>()

    private val streamFrames = ArrayDeque<StreamFrame>()
    private val operationFrames = ArrayDeque<OperationFrame>()
    private var activeTextSource: TextSource? = null

    override fun processPage(page: PDPage) {
      streamFrames.addLast(StreamFrame(page))
      try {
        super.processPage(page)
      } finally {
        streamFrames.removeLast()
      }
    }

    override fun showForm(form: PDFormXObject) {
      val owner = form.cosObject
      formVisits[owner] = (formVisits[owner] ?: 0) + 1
      streamFrames.addLast(StreamFrame(form))
      try {
        super.showForm(form)
      } finally {
        streamFrames.removeLast()
      }
    }

    override fun processOperator(operator: Operator, arguments: MutableList<COSBase>) {
      val stream = streamFrames.lastOrNull()
        ?: return super.processOperator(operator, arguments)

      // PDFBox internally invokes operators such as T* while processing quote
      // operators. Those are not separate tokens in the source stream. A new
      // operator frame is created only when the current stream changes or there
      // is no active operator for this stream (for example entering a Form XObject).
      val parent = operationFrames.lastOrNull()
      val isSourceOperator = parent == null || parent.stream !== stream
      if (!isSourceOperator) {
        super.processOperator(operator, arguments)
        return
      }

      val frame = OperationFrame(
        stream = stream,
        index = stream.nextOperatorIndex++,
        name = operator.name,
        arguments = arguments.toList()
      )
      operationFrames.addLast(frame)
      try {
        super.processOperator(operator, arguments)
      } finally {
        operationFrames.removeLast()
      }
    }

    override fun showTextString(string: ByteArray) {
      val operation = operationFrames.lastOrNull()
      val previous = activeTextSource
      if (operation != null) {
        val operandIndex = operation.arguments.indexOfLast { it is COSString }
        activeTextSource = if (operandIndex >= 0) {
          TextSource(operation.stream.owner, operation.index, operandIndex, null)
        } else null
      }
      try {
        super.showTextString(string)
      } finally {
        activeTextSource = previous
      }
    }

    override fun showTextStrings(array: COSArray) {
      val operation = operationFrames.lastOrNull()
      val textState = graphicsState.textState
      val font = textState.font
      val fontSize = textState.fontSize
      val horizontalScaling = textState.horizontalScaling / 100f
      val vertical = font?.isVertical == true
      val arrayOperandIndex = operation?.arguments?.indexOfFirst { it === array } ?: 0

      for (index in 0 until array.size()) {
        when (val item = array.getObject(index)) {
          is COSNumber -> {
            val adjustment = item.floatValue()
            val tx: Float
            val ty: Float
            if (vertical) {
              tx = 0f
              ty = -adjustment / 1000f * fontSize
            } else {
              tx = -adjustment / 1000f * fontSize * horizontalScaling
              ty = 0f
            }
            applyTextAdjustment(tx, ty)
          }
          is COSString -> {
            val previous = activeTextSource
            activeTextSource = if (operation != null) {
              TextSource(operation.stream.owner, operation.index, arrayOperandIndex, index)
            } else null
            try {
              super.showTextString(item.bytes)
            } finally {
              activeTextSource = previous
            }
          }
          else -> throw IllegalArgumentException("Unsupported item inside a PDF TJ text array.")
        }
      }
    }

    /**
     * Mirrors PDFStreamEngine's text decoding/advance loop so each code can be
     * associated with its precise byte range before PDFBox advances the text matrix.
     */
    override fun showText(string: ByteArray) {
      val source = activeTextSource
        ?: throw IllegalArgumentException("The selected glyph could not be linked to its source PDF text operation.")
      val state = graphicsState
      val textState = state.textState
      val font = textState.font
        ?: throw IllegalArgumentException("The PDF text operation has no active font.")
      val fontSize = textState.fontSize
      val horizontalScaling = textState.horizontalScaling / 100f
      val characterSpacing = textState.characterSpacing
      val input = ByteArrayInputStream(string)
      var byteOffset = 0

      val parameters = Matrix(
        fontSize * horizontalScaling, 0f,
        0f, fontSize,
        0f, textState.rise
      )

      while (input.available() > 0) {
        val before = input.available()
        val code = font.readCode(input)
        val codeLength = before - input.available()
        if (codeLength <= 0) break
        val byteStart = byteOffset
        byteOffset += codeLength

        val unicode = font.toUnicode(code)
        val wordSpacing = if (codeLength == 1 && code == 32) textState.wordSpacing else 0f
        val textRenderingMatrix = parameters.multiply(getTextMatrix())
          .multiply(state.currentTransformationMatrix)

        if (font.isVertical) {
          textRenderingMatrix.translate(font.getPositionVector(code))
        }

        val displacement = font.getDisplacement(code)
        recordGlyph(
          source = source,
          byteStart = byteStart,
          byteEnd = byteOffset,
          unicode = unicode,
          font = font,
          textState = textState,
          textRenderingMatrix = textRenderingMatrix,
          displacement = displacement,
          wordSpacing = wordSpacing
        )

        val tx: Float
        val ty: Float
        if (font.isVertical) {
          tx = 0f
          ty = displacement.y * fontSize + characterSpacing + wordSpacing
        } else {
          tx = (displacement.x * fontSize + characterSpacing + wordSpacing) * horizontalScaling
          ty = 0f
        }
        getTextMatrix().concatenate(Matrix.getTranslateInstance(tx, ty))
      }
    }

    private fun recordGlyph(
      source: TextSource,
      byteStart: Int,
      byteEnd: Int,
      unicode: String?,
      font: PDFont,
      textState: PDTextState,
      textRenderingMatrix: Matrix,
      displacement: Vector,
      wordSpacing: Float
    ) {
      val page = getCurrentPage() ?: return
      val crop = page.cropBox
      val box = try {
        font.boundingBox
      } catch (_: Exception) {
        null
      }

      val llx = (box?.lowerLeftX ?: 0f) / 1000f
      val lly = (box?.lowerLeftY ?: -220f) / 1000f
      val urx = (box?.upperRightX ?: 1000f) / 1000f
      val ury = (box?.upperRightY ?: 780f) / 1000f

      fun transform(x: Float, y: Float): Pair<Float, Float> {
        val px = textRenderingMatrix.getValue(0, 0) * x +
          textRenderingMatrix.getValue(1, 0) * y +
          textRenderingMatrix.getValue(2, 0)
        val py = textRenderingMatrix.getValue(0, 1) * x +
          textRenderingMatrix.getValue(1, 1) * y +
          textRenderingMatrix.getValue(2, 1)
        return Pair(px, py)
      }

      val corners = listOf(
        transform(llx, lly), transform(llx, ury),
        transform(urx, lly), transform(urx, ury)
      )
      val minX = corners.minOf { it.first }
      val maxX = corners.maxOf { it.first }
      val minY = corners.minOf { it.second }
      val maxY = corners.maxOf { it.second }

      // PDF user space is bottom-left based; the viewer's selection rectangles
      // use crop-box-relative coordinates with a top-left origin.
      val left = minX - crop.lowerLeftX
      val top = crop.upperRightY - maxY
      val right = maxX - crop.lowerLeftX
      val bottom = crop.upperRightY - minY

      val fontSize = textState.fontSize
      val hScale = textState.horizontalScaling / 100f
      val advance = if (font.isVertical) {
        displacement.y * fontSize + textState.characterSpacing + wordSpacing
      } else {
        (displacement.x * fontSize + textState.characterSpacing + wordSpacing) * hScale
      }
      val a = textRenderingMatrix.getValue(0, 0)
      val b = textRenderingMatrix.getValue(0, 1)
      val horizontal = abs(b) < max(0.5f, abs(a) * 0.025f) && !font.isVertical

      val colorKey = try {
        state.nonStrokingColor.components.joinToString(",") { "%.4f".format(Locale.US, it) }
      } catch (_: Exception) {
        "unknown"
      }
      glyphs.add(
        GlyphRecord(
          sequence = glyphs.size,
          unicode = unicode,
          source = source,
          byteStart = byteStart,
          byteEnd = byteEnd,
          font = font,
          fontName = font.name ?: "Unknown",
          fontSize = fontSize,
          horizontalScaling = hScale,
          characterSpacing = textState.characterSpacing,
          wordSpacing = textState.wordSpacing,
          renderingMode = textState.renderingMode.toString(),
          colorKey = colorKey,
          advance = advance,
          left = left,
          top = top,
          right = right,
          bottom = bottom,
          horizontal = horizontal
        )
      )
    }
  }

  fun replace(
    document: PDDocument,
    pageNumber: Int,
    originalText: String,
    replacementText: String,
    x: Double,
    y: Double,
    width: Double,
    height: Double
  ) {
    val searchText = originalText.trim()
    if (searchText.isEmpty()) throw IllegalArgumentException("Select a text line before editing it.")
    if (replacementText.contains('\n') || replacementText.contains('\r')) {
      throw IllegalArgumentException("Edit one PDF line at a time. Line breaks are not supported in a single-line text selection.")
    }
    if (pageNumber < 1 || pageNumber > document.numberOfPages) {
      throw IllegalArgumentException("Page $pageNumber does not exist in this PDF.")
    }

    val page = document.getPage(pageNumber - 1)
    if (page.rotation % 360 != 0) {
      throw IllegalArgumentException("Rotate this page to its normal orientation before editing its text.")
    }

    val engine = GlyphTraceEngine()
    engine.processPage(page)
    val selected = engine.glyphs.filter { glyph ->
      val centerX = (glyph.left + glyph.right) / 2f
      val centerY = (glyph.top + glyph.bottom) / 2f
      centerX >= x.toFloat() - 3f &&
        centerX <= (x + width).toFloat() + 3f &&
        centerY >= y.toFloat() - 5f &&
        centerY <= (y + height).toFloat() + 5f
    }.sortedBy { it.sequence }

    if (selected.isEmpty()) {
      throw IllegalArgumentException("The selected text could not be mapped to its original PDF glyphs. Tap the text again.")
    }
    if (selected.any { it.unicode.isNullOrEmpty() }) {
      throw IllegalArgumentException("This PDF font does not contain a usable Unicode map for every selected character. The document was not changed.")
    }
    if (selected.any { !it.horizontal }) {
      throw IllegalArgumentException("Rotated or vertical text is not yet supported by the custom inline editor.")
    }

    val reconstructed = selected.joinToString("") { it.unicode ?: "" }
    if (normalizeText(reconstructed) != normalizeText(searchText)) {
      throw IllegalArgumentException(
        "The selected line could not be matched exactly to the PDF's encoded glyphs. Try selecting a single complete text line."
      )
    }

    val baselineCenters = selected.map { (it.top + it.bottom) / 2f }
    val baselineSpread = (baselineCenters.maxOrNull() ?: 0f) - (baselineCenters.minOrNull() ?: 0f)
    val averageSize = selected.map { it.fontSize }.average().toFloat()
    if (baselineSpread > max(3f, averageSize * 0.45f)) {
      throw IllegalArgumentException("Select one text line at a time. The selected area contains multiple lines.")
    }

    val first = selected.first()
    if (selected.any { !sameStyle(first, it) }) {
      throw IllegalArgumentException("This selection uses more than one font style or colour. Select a single consistently styled line.")
    }

    val owners = selected.map { it.source.owner }.distinctBy { System.identityHashCode(it) }
    if (owners.size != 1) {
      throw IllegalArgumentException("This line is composed from more than one nested PDF content stream. It cannot be safely edited as one unit yet.")
    }

    val owner = first.source.owner
    if (owner is PDFormXObject) {
      val uses = countFormUses(document, owner.cosObject)
      if (uses != 1 || (engine.formVisits[owner.cosObject] ?: 0) != 1) {
        throw IllegalArgumentException("This PDF reuses the selected form content in multiple places. Editing it could change other occurrences, so the document was left unchanged.")
      }
    }

    val orderedBySource = selected.groupBy {
      SourceKey(it.source.owner, it.source.operatorIndex, it.source.operandIndex, it.source.arrayElementIndex)
    }
    val rangesByOperator = mutableMapOf<Int, MutableList<OperandChange>>()
    var replacementUsed = false

    for ((sourceKey, sourceGlyphs) in orderedBySource.entries.sortedBy { entry ->
      entry.value.minOf { it.sequence }
    }) {
      val sortedGlyphs = sourceGlyphs.sortedBy { it.byteStart }
      val groups = mutableListOf<EditRange>()
      for (glyph in sortedGlyphs) {
        val last = groups.lastOrNull()
        if (last != null && glyph.byteStart == last.end) {
          groups[groups.lastIndex] = last.copy(end = glyph.byteEnd, glyphs = last.glyphs + glyph)
        } else {
          groups.add(EditRange(glyph.byteStart, glyph.byteEnd, listOf(glyph)))
        }
      }
      val originalBytes = findOperandBytes(document, sourceKey)
      if (groups.any { it.start < 0 || it.end > originalBytes.size || it.end <= it.start }) {
        throw IllegalArgumentException("The PDF text byte mapping was inconsistent. The document was not changed.")
      }

      val changes = rangesByOperator.getOrPut(sourceKey.operatorIndex) { mutableListOf() }
      changes.add(
        OperandChange(
          operandIndex = sourceKey.operandIndex,
          arrayElementIndex = sourceKey.arrayElementIndex,
          originalBytes = originalBytes,
          ranges = groups
        )
      )
      // The first selected glyph group in execution order receives the replacement.
      if (!replacementUsed) replacementUsed = true
    }

    val replacementFont = first.font
    val replacementBytes = try {
      replacementFont.encode(replacementText)
    } catch (error: Exception) {
      throw IllegalArgumentException(
        "The original embedded font cannot encode one or more replacement characters. Try text supported by this PDF font.",
        error
      )
    }

    val allGlyphsForFirstSource = selected
    val replacementAdvanceRange = allGlyphsForFirstSource.sumOf { it.advance.toDouble() }.toFloat()
    val replacementElements = buildFittedReplacement(
      replacementFont,
      replacementBytes,
      first,
      replacementAdvanceRange
    )

    val modifications = buildModifications(selected, replacementElements)
    rewriteOwner(document, owner, modifications)
  }

  private fun normalizeText(value: String): String =
    value.filterNot { it.isWhitespace() || it == '\u00ad' || it == '\u200b' }

  private fun sameStyle(a: GlyphRecord, b: GlyphRecord): Boolean {
    return a.font.javaClass == b.font.javaClass &&
      a.fontName == b.fontName &&
      abs(a.fontSize - b.fontSize) < 0.15f &&
      abs(a.horizontalScaling - b.horizontalScaling) < 0.002f &&
      abs(a.characterSpacing - b.characterSpacing) < 0.05f &&
      abs(a.wordSpacing - b.wordSpacing) < 0.05f &&
      a.renderingMode == b.renderingMode &&
      a.colorKey == b.colorKey
  }

  private fun findOperandBytes(document: PDDocument, key: SourceKey): ByteArray {
    val owner = key.owner
    val tokens = parseOwner(owner)
    val (arguments, operator) = argumentsAt(tokens, key.operatorIndex)
    if (key.operandIndex !in arguments.indices) {
      throw IllegalArgumentException("The selected PDF text operand could not be found.")
    }
    val value = arguments[key.operandIndex]
    return if (key.arrayElementIndex == null) {
      (value as? COSString)?.bytes
        ?: throw IllegalArgumentException("The selected PDF text operand is no longer a string.")
    } else {
      val array = value as? COSArray
        ?: throw IllegalArgumentException("The selected PDF text array could not be found.")
      (array.getObject(key.arrayElementIndex) as? COSString)?.bytes
        ?: throw IllegalArgumentException("The selected PDF text fragment could not be found.")
    }
  }

  private fun buildFittedReplacement(
    font: PDFont,
    replacementBytes: ByteArray,
    style: GlyphRecord,
    oldAdvance: Float
  ): List<COSBase> {
    if (replacementBytes.isEmpty()) return emptyList()
    val glyphBytes = splitEncodedGlyphs(font, replacementBytes)
    if (glyphBytes.isEmpty()) return emptyList()

    val newAdvance = measureAdvance(font, replacementBytes, style)
    val denominator = style.fontSize * style.horizontalScaling
    if (abs(denominator) < 0.001f) {
      throw IllegalArgumentException("This PDF text uses zero horizontal scaling and cannot be edited safely.")
    }
    val totalAdjustment = (newAdvance - oldAdvance) * 1000f / denominator

    if (glyphBytes.size == 1) {
      if (abs(totalAdjustment) > 180f) {
        throw IllegalArgumentException("The replacement is too wide for this single-character text box. Use a shorter replacement.")
      }
      val result = mutableListOf<COSBase>(COSString(glyphBytes[0]))
      if (abs(totalAdjustment) > 0.01f) result.add(COSFloat(totalAdjustment))
      return result
    }

    val perGapAdjustment = totalAdjustment / (glyphBytes.size - 1)
    // Keep the original font size and glyph design; fit the replacement into the
    // old line width by adjusting only inter-glyph spacing. Extreme compression
    // is rejected rather than creating visibly colliding characters.
    if (perGapAdjustment > 145f) {
      throw IllegalArgumentException("The replacement is too long for the selected line. Shorten the text to preserve its original font size and layout.")
    }
    val result = mutableListOf<COSBase>()
    glyphBytes.forEachIndexed { index, bytes ->
      result.add(COSString(bytes))
      if (index < glyphBytes.lastIndex && abs(perGapAdjustment) > 0.01f) {
        result.add(COSFloat(perGapAdjustment))
      }
    }
    return result
  }

  private fun splitEncodedGlyphs(font: PDFont, bytes: ByteArray): List<ByteArray> {
    val result = mutableListOf<ByteArray>()
    val input = ByteArrayInputStream(bytes)
    var offset = 0
    while (input.available() > 0) {
      val start = offset
      val before = input.available()
      font.readCode(input)
      val length = before - input.available()
      if (length <= 0) throw IllegalArgumentException("The replacement text could not be encoded as PDF glyphs.")
      offset += length
      result.add(bytes.copyOfRange(start, offset))
    }
    return result
  }

  private fun measureAdvance(font: PDFont, bytes: ByteArray, style: GlyphRecord): Float {
    val input = ByteArrayInputStream(bytes)
    var total = 0f
    while (input.available() > 0) {
      val before = input.available()
      val code = font.readCode(input)
      val length = before - input.available()
      val word = if (length == 1 && code == 32) style.wordSpacing else 0f
      val displacement = font.getDisplacement(code)
      total += (displacement.x * style.fontSize + style.characterSpacing + word) *
        style.horizontalScaling
    }
    return total
  }

  private fun buildModifications(
    selected: List<GlyphRecord>,
    replacementElements: List<COSBase>
  ): Map<Any, StreamChanges> {
    val owner = selected.first().source.owner
    val grouped = selected.groupBy { it.source.operatorIndex }
    val changes = mutableMapOf<Int, MutableList<OperandChange>>()
    var inserted = false

    for ((operatorIndex, glyphsAtOperator) in grouped.toSortedMap()) {
      val byOperand = glyphsAtOperator.groupBy {
        it.source.operandIndex to it.source.arrayElementIndex
      }
      for ((operandPair, glyphs) in byOperand.entries.sortedBy { entry ->
        entry.value.minOf { it.sequence }
      }) {
        val ranges = mutableListOf<EditRange>()
        val ordered = glyphs.sortedBy { it.byteStart }
        for (glyph in ordered) {
          val last = ranges.lastOrNull()
          if (last != null && glyph.byteStart == last.end) {
            ranges[ranges.lastIndex] = last.copy(end = glyph.byteEnd, glyphs = last.glyphs + glyph)
          } else {
            ranges.add(EditRange(glyph.byteStart, glyph.byteEnd, listOf(glyph)))
          }
        }
        val source = glyphs.first().source
        val originalBytes = sourceStringBytes(owner, source)
        changes.getOrPut(operatorIndex) { mutableListOf() }.add(
          OperandChange(
            operandIndex = operandPair.first,
            arrayElementIndex = operandPair.second,
            originalBytes = originalBytes,
            ranges = ranges
          ).let { change ->
            // Only the first selected byte range receives the replacement. This
            // is determined globally by execution order, not by COSString index.
            if (!inserted) {
              inserted = true
              change.copy(ranges = change.ranges.mapIndexed { index, range ->
                if (index == 0) range.copy(glyphs = range.glyphs + replacementMarker) else range
              })
            } else change
          }
        )
      }
    }
    val changesByOperator = changes.mapValues { it.value.toList() }
    return mapOf(owner to StreamChanges(owner, changesByOperator))
  }

  // Marker used only while building the operator rewrite plan.
  private val replacementMarker = GlyphRecord(
    sequence = Int.MIN_VALUE,
    unicode = null,
    source = TextSource(Any(), -1, -1, null),
    byteStart = -1,
    byteEnd = -1,
    font = object : PDFont() {},
    fontName = "",
    fontSize = 1f,
    horizontalScaling = 1f,
    characterSpacing = 0f,
    wordSpacing = 0f,
    renderingMode = "",
    colorKey = "",
    advance = 0f,
    left = 0f,
    top = 0f,
    right = 0f,
    bottom = 0f,
    horizontal = true
  )

  private fun sourceStringBytes(document: PDDocument, source: TextSource): ByteArray {
    val tokens = parseOwner(source.owner)
    val (arguments, _) = argumentsAt(tokens, source.operatorIndex)
    val operand = arguments.getOrNull(source.operandIndex)
      ?: throw IllegalArgumentException("The source text operand is missing.")
    return if (source.arrayElementIndex == null) {
      (operand as? COSString)?.bytes
        ?: throw IllegalArgumentException("The source text operand is not a PDF string.")
    } else {
      val array = operand as? COSArray
        ?: throw IllegalArgumentException("The source text array is missing.")
      (array.getObject(source.arrayElementIndex) as? COSString)?.bytes
        ?: throw IllegalArgumentException("The source text fragment is not a PDF string.")
    }
  }

  private fun parseOwner(owner: Any): MutableList<Any> {
    val parser = when (owner) {
      is PDPage -> PDFStreamParser(owner)
      is PDFormXObject -> PDFStreamParser(owner)
      else -> throw IllegalArgumentException("This PDF text is stored in an unsupported content stream.")
    }
    parser.parse()
    return parser.tokens.toMutableList()
  }

  private fun argumentsAt(tokens: List<Any>, targetOperatorIndex: Int): Pair<List<COSBase>, Operator> {
    val arguments = mutableListOf<COSBase>()
    var currentIndex = 0
    for (token in tokens) {
      if (token is Operator) {
        if (currentIndex == targetOperatorIndex) return Pair(arguments.toList(), token)
        currentIndex += 1
        arguments.clear()
      } else if (token is COSBase) {
        arguments.add(token)
      }
    }
    throw IllegalArgumentException("The original PDF text operator could not be found.")
  }

  private fun rewriteOwner(
    document: PDDocument,
    owner: Any,
    modifications: Map<Any, StreamChanges>
  ) {
    val streamChanges = modifications[owner]
      ?: throw IllegalArgumentException("No editable text operations were found for this selection.")
    val tokens = parseOwner(owner)
    val output = mutableListOf<Any>()
    val arguments = mutableListOf<COSBase>()
    var operatorIndex = 0

    for (token in tokens) {
      if (token is Operator) {
        val changes = streamChanges.byOperator[operatorIndex]
        if (changes.isNullOrEmpty()) {
          output.addAll(arguments)
          output.add(token)
        } else {
          val changedArguments = arguments.toMutableList()
          val modifiedArrayElements = mutableMapOf<Int, MutableList<COSBase>>()
          for (change in changes) {
            val originalOperand = changedArguments.getOrNull(change.operandIndex)
              ?: throw IllegalArgumentException("The selected text operand could not be rewritten.")
            if (change.arrayElementIndex == null) {
              val string = originalOperand as? COSString
                ?: throw IllegalArgumentException("The selected PDF text operand changed unexpectedly.")
              val edited = rewriteString(string.bytes, change, changes)
              changedArguments[change.operandIndex] = edited
            } else {
              val array = originalOperand as? COSArray
                ?: throw IllegalArgumentException("The selected PDF TJ array changed unexpectedly.")
              val elements = modifiedArrayElements.getOrPut(change.operandIndex) {
                (0 until array.size()).flatMap { index ->
                  val item = array.getObject(index)
                  if (item is COSBase) listOf(item) else emptyList()
                }.toMutableList()
              }
              val replacement = rewriteString(
                (array.getObject(change.arrayElementIndex) as? COSString)?.bytes
                  ?: throw IllegalArgumentException("The selected TJ fragment is no longer a string."),
                change,
                changes
              )
              elements.removeAt(change.arrayElementIndex)
              elements.addAll(change.arrayElementIndex, replacement)
            }
          }
          for ((operandIndex, elements) in modifiedArrayElements) {
            val replacementArray = COSArray()
            elements.forEach { replacementArray.add(it) }
            changedArguments[operandIndex] = replacementArray
          }

          when (token.name) {
            "Tj" -> {
              output.addAll(changedArguments)
              output.add(Operator.getOperator("TJ"))
            }
            "TJ" -> {
              output.addAll(changedArguments)
              output.add(token)
            }
            "'" -> {
              output.add(Operator.getOperator("T*"))
              output.addAll(changedArguments)
              output.add(Operator.getOperator("TJ"))
            }
            "\"" -> {
              if (changedArguments.size < 3) {
                throw IllegalArgumentException("The PDF double-quote text operation is malformed.")
              }
              output.add(changedArguments[0])
              output.add(Operator.getOperator("Tw"))
              output.add(changedArguments[1])
              output.add(Operator.getOperator("Tc"))
              output.add(Operator.getOperator("T*"))
              output.add(changedArguments[2])
              output.add(Operator.getOperator("TJ"))
            }
            else -> throw IllegalArgumentException("This PDF text-show operator cannot be rewritten safely.")
          }
        }
        operatorIndex += 1
        arguments.clear()
      } else if (token is COSBase) {
        arguments.add(token)
      }
    }
    if (arguments.isNotEmpty()) output.addAll(arguments)

    when (owner) {
      is PDPage -> {
        val rewritten = com.tom_roush.pdfbox.pdmodel.common.PDStream(document)
        rewritten.createOutputStream().use { stream ->
          ContentStreamWriter(stream).writeTokens(output)
        }
        owner.setContents(rewritten)
      }
      is PDFormXObject -> {
        owner.cosObject.createOutputStream().use { stream ->
          ContentStreamWriter(stream).writeTokens(output)
        }
      }
    }
  }

  private fun rewriteString(
    originalBytes: ByteArray,
    change: OperandChange,
    allChangesAtOperator: List<OperandChange>
  ): List<COSBase> {
    val result = mutableListOf<COSBase>()
    var cursor = 0
    for (range in change.ranges.sortedBy { it.start }) {
      if (range.start < cursor || range.end > originalBytes.size) {
        throw IllegalArgumentException("The selected PDF byte ranges overlap or are outside their text string.")
      }
      if (range.start > cursor) {
        result.add(COSString(originalBytes.copyOfRange(cursor, range.start)))
      }
      val replacement = range.glyphs.firstOrNull { it.sequence == Int.MIN_VALUE }
      if (replacement != null) {
        // The replacement elements are attached to the first selected range below.
        result.addAll(pendingReplacementElements)
      } else {
        val style = range.glyphs.first()
        val deletedAdvance = range.glyphs.sumOf { it.advance.toDouble() }.toFloat()
        val denominator = style.fontSize * style.horizontalScaling
        if (abs(denominator) < 0.001f) {
          throw IllegalArgumentException("A selected PDF text run uses zero horizontal scaling.")
        }
        val compensation = -deletedAdvance * 1000f / denominator
        if (abs(compensation) > 0.01f) result.add(COSFloat(compensation))
      }
      cursor = range.end
    }
    if (cursor < originalBytes.size) {
      result.add(COSString(originalBytes.copyOfRange(cursor, originalBytes.size)))
    }
    return result
  }

  private var pendingReplacementElements: List<COSBase> = emptyList()

  private fun countFormUses(document: PDDocument, target: Any): Int {
    var count = 0
    for (page in document.pages) {
      count += countFormInResources(page.resources, target, mutableSetOf())
    }
    return count
  }

  private fun countFormInResources(resources: PDResources?, target: Any, path: MutableSet<Any>): Int {
    if (resources == null) return 0
    var total = 0
    for (name in resources.xObjectNames) {
      val xObject = try { resources.getXObject(name) } catch (_: Exception) { null }
      if (xObject is PDFormXObject) {
        val key = xObject.cosObject
        if (key === target) total += 1
        if (path.add(key)) {
          total += countFormInResources(xObject.resources, target, path)
          path.remove(key)
        }
      }
    }
    return total
  }
}

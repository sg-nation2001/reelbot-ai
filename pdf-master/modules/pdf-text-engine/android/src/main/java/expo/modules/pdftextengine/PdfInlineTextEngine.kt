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
import com.tom_roush.pdfbox.pdmodel.common.PDStream
import com.tom_roush.pdfbox.pdmodel.graphics.form.PDFormXObject
import com.tom_roush.pdfbox.pdmodel.graphics.form.PDTransparencyGroup
import com.tom_roush.pdfbox.pdmodel.font.PDFont
import com.tom_roush.pdfbox.pdmodel.graphics.state.PDTextState
import com.tom_roush.pdfbox.util.Matrix
import com.tom_roush.pdfbox.util.Vector
import java.io.ByteArrayInputStream
import java.util.ArrayDeque
import java.util.Locale
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/**
 * Glyph-to-content-stream editing for ordinary horizontal PDF text.
 *
 * PDFBox executes the source stream and reports each glyph together with its
 * text-rendering matrix. The trace records the exact COSString byte range that
 * produced each glyph, including text split among several Tj/TJ operations and
 * text held in a Form XObject. Rewriting happens on those original operands,
 * retaining their font resources, text state, colour and rendering mode.
 *
 * For safety this implementation edits one consistently styled horizontal line
 * at a time. It refuses shared form streams, mixed styles, missing Unicode maps,
 * rotated pages and replacement strings that would require extreme spacing
 * compression. Those cases are not silently redrawn in a substitute font.
 */
internal object PdfInlineTextEngine {
  private data class StreamFrame(val owner: Any, var nextOperatorIndex: Int = 0)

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
    val positionEpoch: Int,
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
    val colorHex: String,
    val advance: Float,
    val originX: Float,
    val horizontalScaleX: Float,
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
    val glyphs: List<GlyphRecord>,
    val insertReplacement: Boolean
  )

  private data class OperandChange(
    val operandIndex: Int,
    val arrayElementIndex: Int?,
    val positionEpoch: Int,
    val originalBytes: ByteArray,
    val ranges: List<EditRange>
  )

  private data class StreamChanges(
    val owner: Any,
    val byOperator: Map<Int, List<OperandChange>>,
    val replacementElements: List<COSBase>
  )

  private class GlyphTraceEngine : PDFStreamEngine() {
    val glyphs = mutableListOf<GlyphRecord>()
    val formVisits = mutableMapOf<Any, Int>()

    private val streamFrames = ArrayDeque<StreamFrame>()
    private val operationFrames = ArrayDeque<OperationFrame>()
    private var activeTextSource: TextSource? = null
    private var positionEpoch = 0
    private var activeByteSpans: List<Pair<Int, Int>> = emptyList()
    private var activeByteSpanIndex = 0

    override fun processPage(page: PDPage) {
      streamFrames.addLast(StreamFrame(page))
      try {
        super.processPage(page)
      } finally {
        streamFrames.removeLast()
      }
    }

    override fun showForm(form: PDFormXObject) {
      val streamKey = form.cosObject
      formVisits[streamKey] = (formVisits[streamKey] ?: 0) + 1
      streamFrames.addLast(StreamFrame(form))
      try {
        super.showForm(form)
      } finally {
        streamFrames.removeLast()
      }
    }

    override fun showTransparencyGroup(group: PDTransparencyGroup) {
      val streamKey = group.cosObject
      formVisits[streamKey] = (formVisits[streamKey] ?: 0) + 1
      streamFrames.addLast(StreamFrame(group))
      try {
        super.showTransparencyGroup(group)
      } finally {
        streamFrames.removeLast()
      }
    }

    override fun processOperator(operator: Operator, arguments: MutableList<COSBase>) {
      if (operator.name == "BT" || operator.name == "Tm" ||
        operator.name == "Td" || operator.name == "TD" || operator.name == "T*") {
        positionEpoch += 1
      }
      val stream = streamFrames.peekLast()
      if (stream == null) {
        super.processOperator(operator, arguments)
        return
      }

      // Text operator processors can recursively call T*, Tw and Tc. Those
      // calls aren't source tokens. A nested Form XObject changes the stream
      // frame, so its operators correctly receive their own source indexes.
      val parent = operationFrames.peekLast()
      val isSourceOperator = parent == null || parent.stream !== stream
      if (!isSourceOperator) {
        super.processOperator(operator, arguments)
        return
      }

      val frame = OperationFrame(stream, stream.nextOperatorIndex++, operator.name, arguments.toList())
      operationFrames.addLast(frame)
      try {
        super.processOperator(operator, arguments)
      } finally {
        operationFrames.removeLast()
      }
    }

    override fun showTextString(string: ByteArray) {
      val operation = operationFrames.peekLast()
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
      val operation = operationFrames.peekLast()
      val textState = graphicsState.textState
      val font = textState.font
      val fontSize = textState.fontSize
      val horizontalScaling = textState.horizontalScaling / 100f
      val vertical = font?.isVertical == true
      val operandIndex = operation?.arguments?.indexOfFirst { it === array } ?: 0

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
              TextSource(operation.stream.owner, operation.index, operandIndex, index)
            } else null
            try {
              super.showTextString(item.bytes)
            } finally {
              activeTextSource = previous
            }
          }
          else -> throw IllegalArgumentException("Unsupported item in a PDF text-adjustment array.")
        }
      }
    }

    /**
     * Decode byte boundaries once, then let PDFBox execute the text-show
     * operation itself. Its showGlyph callback supplies the exact text-rendering
     * matrix and displacement used by the renderer, avoiding a second,
     * potentially divergent reimplementation of PDF text positioning.
     */
    override fun showText(string: ByteArray) {
      val source = activeTextSource
      val font = graphicsState.textState.font
        ?: throw IllegalArgumentException("The selected text has no active PDF font.")
      if (source == null) {
        super.showText(string)
        return
      }
      val previousSpans = activeByteSpans
      val previousIndex = activeByteSpanIndex
      val spans = mutableListOf<Pair<Int, Int>>()
      val input = ByteArrayInputStream(string)
      var offset = 0
      while (input.available() > 0) {
        val before = input.available()
        font.readCode(input)
        val length = before - input.available()
        if (length <= 0) {
          throw IllegalArgumentException("The PDF font returned an invalid character-code length.")
        }
        spans.add(Pair(offset, offset + length))
        offset += length
      }
      activeByteSpans = spans
      activeByteSpanIndex = 0
      try {
        super.showText(string)
      } finally {
        activeByteSpans = previousSpans
        activeByteSpanIndex = previousIndex
      }
    }

    override fun showGlyph(
      textRenderingMatrix: Matrix,
      font: PDFont,
      code: Int,
      unicode: String?,
      displacement: Vector
    ) {
      val source = activeTextSource
      val span = activeByteSpans.getOrNull(activeByteSpanIndex++)
      if (source == null || span == null) return
      recordGlyph(
        source = source,
        byteStart = span.first,
        byteEnd = span.second,
        unicode = unicode,
        code = code,
        font = font,
        textState = graphicsState.textState,
        renderingMatrix = textRenderingMatrix,
        displacement = displacement
      )
    }

    private fun recordGlyph(
      source: TextSource,
      byteStart: Int,
      byteEnd: Int,
      unicode: String?,
      code: Int,
      font: PDFont,
      textState: PDTextState,
      renderingMatrix: Matrix,
      displacement: Vector
    ) {
      val page = getCurrentPage() ?: return
      val crop = page.cropBox
      val box = try { font.boundingBox } catch (_: Exception) { null }
      val descriptor = try { font.fontDescriptor } catch (_: Exception) { null }
      val ascent = ((descriptor?.ascent?.takeIf { it > 0f } ?: box?.upperRightY ?: 780f) / 1000f)
      val descent = ((descriptor?.descent?.takeIf { it < 0f } ?: box?.lowerLeftY ?: -220f) / 1000f)

      fun transform(px: Float, py: Float): Pair<Float, Float> {
        val x = renderingMatrix.getValue(0, 0) * px +
          renderingMatrix.getValue(1, 0) * py + renderingMatrix.getValue(2, 0)
        val y = renderingMatrix.getValue(0, 1) * px +
          renderingMatrix.getValue(1, 1) * py + renderingMatrix.getValue(2, 1)
        return Pair(x, y)
      }

      // Use the glyph's actual text advance for its horizontal hit box. Using the
      // whole font bounding box here makes every character overlap its neighbours.
      val corners = listOf(
        transform(0f, descent),
        transform(0f, ascent),
        transform(displacement.x, descent),
        transform(displacement.x, ascent)
      )
      val minX = corners.minOf { it.first }
      val maxX = corners.maxOf { it.first }
      val minY = corners.minOf { it.second }
      val maxY = corners.maxOf { it.second }
      val left = minX - crop.lowerLeftX
      val top = crop.upperRightY - maxY
      val right = maxX - crop.lowerLeftX
      val bottom = crop.upperRightY - minY

      val horizontalScaling = textState.horizontalScaling / 100f
      val inputWordSpacing = if (byteEnd - byteStart == 1 && code == 32) textState.wordSpacing else 0f
      val advance = if (font.isVertical) {
        displacement.y * textState.fontSize + textState.characterSpacing + inputWordSpacing
      } else {
        (displacement.x * textState.fontSize + textState.characterSpacing + inputWordSpacing) * horizontalScaling
      }
      val textScaleDenominator = textState.fontSize * horizontalScaling
      val horizontalScaleX = if (abs(textScaleDenominator) > 0.001f) {
        renderingMatrix.getValue(0, 0) / textScaleDenominator
      } else 0f
      val horizontal = !font.isVertical &&
        abs(renderingMatrix.getValue(0, 1)) < max(0.5f, abs(renderingMatrix.getValue(0, 0)) * 0.025f)
      val nonStrokingColor = try {
        graphicsState.nonStrokingColor.components.joinToString(",") {
          "%.4f".format(Locale.US, it)
        }
      } catch (_: Exception) { "unknown" }
      val strokingColor = try {
        graphicsState.strokingColor.components.joinToString(",") {
          "%.4f".format(Locale.US, it)
        }
      } catch (_: Exception) { "unknown" }
      val colorKey = "fill=$nonStrokingColor;stroke=$strokingColor"
      val colorHex = try {
        val chosen = if (textState.renderingMode.toString().contains("STROKE") &&
          !textState.renderingMode.toString().contains("FILL")) {
          graphicsState.strokingColor
        } else {
          graphicsState.nonStrokingColor
        }
        "#%06X".format(Locale.US, chosen.toRGB())
      } catch (_: Exception) {
        "#202633"
      }

      glyphs.add(
        GlyphRecord(
          sequence = glyphs.size,
          positionEpoch = positionEpoch,
          unicode = unicode,
          source = source,
          byteStart = byteStart,
          byteEnd = byteEnd,
          font = font,
          fontName = font.name ?: "Unknown",
          fontSize = textState.fontSize,
          horizontalScaling = horizontalScaling,
          characterSpacing = textState.characterSpacing,
          wordSpacing = textState.wordSpacing,
          renderingMode = textState.renderingMode.toString(),
          colorKey = colorKey,
          colorHex = colorHex,
          advance = advance,
          originX = renderingMatrix.getValue(2, 0) - crop.lowerLeftX,
          horizontalScaleX = horizontalScaleX,
          left = left,
          top = top,
          right = right,
          bottom = bottom,
          horizontal = horizontal
        )
      )
    }
  }

  /**
   * Extract selectable line blocks from the same glyph trace used for editing.
   * This keeps UI tap geometry and native byte mapping in one coordinate system.
   */
  fun extractPage(document: PDDocument, pageNumber: Int): Map<String, Any> {
    if (pageNumber < 1 || pageNumber > document.numberOfPages) {
      throw IllegalArgumentException("Page $pageNumber does not exist in this PDF.")
    }
    val page = document.getPage(pageNumber - 1)
    val crop = page.cropBox
    val engine = GlyphTraceEngine()
    engine.processPage(page)

    val visible = engine.glyphs.filter {
      !it.unicode.isNullOrEmpty() && it.right >= it.left && it.bottom >= it.top
    }
    val lineBuckets = mutableListOf<MutableList<GlyphRecord>>()
    for (glyph in visible.sortedWith(compareBy<GlyphRecord>({ (it.top + it.bottom) / 2f }, { it.originX }, { it.sequence }))) {
      val baseline = (glyph.top + glyph.bottom) / 2f
      val line = lineBuckets.firstOrNull { bucket ->
        val first = bucket.first()
        val baselineDifference = abs((first.top + first.bottom) / 2f - baseline)
        baselineDifference <= max(2.5f, min(first.fontSize, glyph.fontSize) * 0.42f) &&
          sameStyle(first, glyph)
      }
      if (line == null) lineBuckets.add(mutableListOf(glyph)) else line.add(glyph)
    }

    val blocks = mutableListOf<Map<String, Any>>()
    for (bucket in lineBuckets) {
      val ordered = bucket.sortedWith(compareBy<GlyphRecord>({ it.originX }, { it.sequence }))
      val segments = mutableListOf<MutableList<GlyphRecord>>()
      for (glyph in ordered) {
        val last = segments.lastOrNull()?.lastOrNull()
        val gap = if (last == null) 0f else glyph.originX -
          (last.originX + last.advance * last.horizontalScaleX)
        val splitDistance = max(28f, glyph.fontSize * 3.0f)
        if (last == null || gap <= splitDistance) {
          if (segments.isEmpty()) segments.add(mutableListOf())
          segments.last().add(glyph)
        } else {
          segments.add(mutableListOf(glyph))
        }
      }

      for (segment in segments) {
        if (segment.isEmpty()) continue
        val lineGlyphs = segment.sortedBy { it.sequence }
        val text = lineGlyphs.joinToString("") { it.unicode ?: "" }.trim()
        if (text.isEmpty()) continue
        val left = segment.minOf { it.left }
        val top = segment.minOf { it.top }
        val right = segment.maxOf { it.right }
        val bottom = segment.maxOf { it.bottom }
        if (right <= left || bottom <= top) continue

        val first = segment.first()
        val fontName = first.fontName
        val normalized = fontName.lowercase(Locale.ROOT)
        blocks.add(
          mapOf(
            "text" to text,
            "x" to left.toDouble(),
            "y" to max(0f, top).toDouble(),
            "width" to (right - left).toDouble(),
            "height" to (bottom - max(0f, top)).toDouble(),
            "fontSize" to segment.map { it.fontSize }.average(),
            "fontName" to fontName,
            "fontFamily" to when {
              normalized.contains("times") -> "TimesRoman"
              normalized.contains("courier") -> "Courier"
              else -> "Helvetica"
            },
            "bold" to (normalized.contains("bold") || normalized.contains("black") || normalized.contains("demi")),
            "italic" to (normalized.contains("italic") || normalized.contains("oblique")),
            "color" to first.colorHex
          )
        )
      }
    }

    blocks.sortWith(compareBy<Map<String, Any>>({ it["y"] as Double }, { it["x"] as Double }))
    return mapOf(
      "pageNumber" to pageNumber,
      "pageWidth" to crop.width.toDouble(),
      "pageHeight" to crop.height.toDouble(),
      "pageRotation" to page.rotation,
      "blocks" to blocks
    )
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
    val selectedText = originalText.trim()
    if (selectedText.isEmpty()) throw IllegalArgumentException("Select a text line before editing it.")
    if (replacementText.contains('\n') || replacementText.contains('\r')) {
      throw IllegalArgumentException("Edit one text line at a time. Line breaks aren't supported in a single-line selection.")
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
      throw IllegalArgumentException("The embedded font has no usable Unicode mapping for every selected character. The document was not changed.")
    }
    if (selected.any { !it.horizontal }) {
      throw IllegalArgumentException("Rotated or vertical text is not yet supported by the custom inline editor.")
    }

    val reconstructed = selected.joinToString("") { it.unicode ?: "" }
    if (normalizeText(reconstructed) != normalizeText(selectedText)) {
      throw IllegalArgumentException("The selected line could not be matched to the PDF's encoded glyphs. Select one complete text line.")
    }

    val selectedSequences = selected.map { it.sequence }.toHashSet()
    val firstOrigin = selected.minOf { it.originX }
    val lastOrigin = selected.maxOf { it.originX }
    val averageBaseline = selected.map { (it.top + it.bottom) / 2f }.average().toFloat()
    val lineTolerance = max(3f, selected.map { it.fontSize }.average().toFloat() * 0.45f)
    val omittedGlyph = engine.glyphs.any { glyph ->
      glyph.sequence !in selectedSequences &&
        abs((glyph.top + glyph.bottom) / 2f - averageBaseline) <= lineTolerance &&
        glyph.originX > firstOrigin + 0.25f &&
        glyph.originX < lastOrigin - 0.25f
    }
    if (omittedGlyph) {
      throw IllegalArgumentException("The selected area contains another character between its first and last glyph. Select the complete text line to avoid changing unrelated content.")
    }

    val centerYs = selected.map { (it.top + it.bottom) / 2f }
    val lineSpread = (centerYs.maxOrNull() ?: 0f) - (centerYs.minOrNull() ?: 0f)
    val averageSize = selected.map { it.fontSize }.average().toFloat()
    if (lineSpread > max(3f, averageSize * 0.45f)) {
      throw IllegalArgumentException("Select one text line at a time. The selected area contains multiple lines.")
    }
    val first = selected.first()
    if (selected.any { !sameStyle(first, it) }) {
      throw IllegalArgumentException("This selection contains mixed fonts, sizes or colours. Select a single consistently styled line.")
    }

    val owners = selected.map { it.source.owner }.distinct()
    if (owners.size != 1) {
      throw IllegalArgumentException("This line spans more than one PDF content stream and cannot be safely edited as a single line.")
    }
    val owner = first.source.owner
    if (owner is PDFormXObject) {
      if (countFormUses(document, owner.cosObject) != 1 ||
        (engine.formVisits[owner.cosObject] ?: 0) != 1) {
        throw IllegalArgumentException("This form content is reused in multiple places. Editing it could change another occurrence, so the PDF was left unchanged.")
      }
    }

    val replacementBytes = try {
      first.font.encode(replacementText)
    } catch (error: Exception) {
      throw IllegalArgumentException(
        "The original embedded font cannot encode one or more replacement characters. Try characters supported by this PDF font.",
        error
      )
    }
    if (first.horizontalScaleX <= 0.001f ||
      selected.any { abs(it.horizontalScaleX - first.horizontalScaleX) > 0.001f }) {
      throw IllegalArgumentException("This line uses a mirrored or changing page transform. The custom editor cannot safely preserve its text direction.")
    }
    if (selected.zipWithNext().any { (left, right) -> right.originX < left.originX - 0.5f }) {
      throw IllegalArgumentException("This line is not stored in left-to-right reading order and cannot yet be edited safely.")
    }
    // Measure from the actual first glyph origin to the actual last glyph end.
    // This includes TJ positioning numbers between string fragments, which are
    // not represented by summing glyph widths alone.
    val oldAdvance = (selected.last().originX - first.originX) / first.horizontalScaleX +
      selected.last().advance
    val replacementElements = buildFittedReplacement(first.font, replacementBytes, first, oldAdvance)
    val changes = buildChanges(selected, replacementElements)
    rewriteOwner(document, owner, changes)
  }

  private fun normalizeText(value: String): String =
    value.filterNot { it.isWhitespace() || it == '\u00ad' || it == '\u200b' }

  private fun sameStyle(a: GlyphRecord, b: GlyphRecord): Boolean {
    return a.font.cosObject === b.font.cosObject &&
      a.font.javaClass == b.font.javaClass &&
      a.fontName == b.fontName &&
      abs(a.fontSize - b.fontSize) < 0.15f &&
      abs(a.horizontalScaling - b.horizontalScaling) < 0.002f &&
      abs(a.characterSpacing - b.characterSpacing) < 0.05f &&
      abs(a.wordSpacing - b.wordSpacing) < 0.05f &&
      abs(a.horizontalScaleX - b.horizontalScaleX) < 0.001f &&
      a.renderingMode == b.renderingMode &&
      a.colorKey == b.colorKey
  }

  private fun buildFittedReplacement(
    font: PDFont,
    replacementBytes: ByteArray,
    style: GlyphRecord,
    oldAdvance: Float
  ): List<COSBase> {
    if (replacementBytes.isEmpty()) return emptyList()
    val encodedGlyphs = splitEncodedGlyphs(font, replacementBytes)
    if (encodedGlyphs.isEmpty()) return emptyList()

    val newAdvance = measureAdvance(font, replacementBytes, style)
    val denominator = style.fontSize * style.horizontalScaling
    if (abs(denominator) < 0.001f) {
      throw IllegalArgumentException("This PDF text uses zero horizontal scaling and cannot be edited safely.")
    }
    val totalTjAdjustment = (newAdvance - oldAdvance) * 1000f / denominator

    if (encodedGlyphs.size == 1) {
      if (abs(totalTjAdjustment) > 180f) {
        throw IllegalArgumentException("The replacement is too wide for this single-glyph text box. Use a shorter replacement.")
      }
      val result = mutableListOf<COSBase>(COSString(encodedGlyphs[0]))
      if (abs(totalTjAdjustment) > 0.01f) result.add(COSFloat(totalTjAdjustment))
      return result
    }

    val perGapAdjustment = totalTjAdjustment / (encodedGlyphs.size - 1)
    if (abs(perGapAdjustment) > 145f) {
      throw IllegalArgumentException("The replacement length differs too much to preserve the original line safely. Shorten or slightly expand the replacement and try again.")
    }

    val result = mutableListOf<COSBase>()
    encodedGlyphs.forEachIndexed { index, bytes ->
      result.add(COSString(bytes))
      if (index < encodedGlyphs.lastIndex && abs(perGapAdjustment) > 0.01f) {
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
      if (length <= 0) throw IllegalArgumentException("The replacement text could not be divided into encoded PDF glyphs.")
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
      val wordSpace = if (length == 1 && code == 32) style.wordSpacing else 0f
      val displacement = font.getDisplacement(code)
      total += (displacement.x * style.fontSize + style.characterSpacing + wordSpace) *
        style.horizontalScaling
    }
    return total
  }

  private fun buildChanges(
    selected: List<GlyphRecord>,
    replacementElements: List<COSBase>
  ): StreamChanges {
    val owner = selected.first().source.owner
    val bySource = selected.groupBy {
      SourceKey(
        it.source.owner, it.source.operatorIndex,
        it.source.operandIndex, it.source.arrayElementIndex
      )
    }
    val allRanges = mutableListOf<Pair<SourceKey, EditRange>>()

    for ((sourceKey, sourceGlyphs) in bySource) {
      val ordered = sourceGlyphs.sortedBy { it.byteStart }
      val ranges = mutableListOf<EditRange>()
      for (glyph in ordered) {
        val last = ranges.lastOrNull()
        if (last != null && glyph.byteStart == last.end) {
          ranges[ranges.lastIndex] = last.copy(
            end = glyph.byteEnd,
            glyphs = last.glyphs + glyph
          )
        } else {
          ranges.add(EditRange(glyph.byteStart, glyph.byteEnd, listOf(glyph), false))
        }
      }
      ranges.forEach { allRanges.add(Pair(sourceKey, it)) }
    }

    val firstRange = allRanges.minByOrNull { pair -> pair.second.glyphs.minOf { it.sequence } }
      ?: throw IllegalArgumentException("No source PDF text ranges were found.")
    val changesByOperator = mutableMapOf<Int, MutableList<OperandChange>>()

    for ((sourceKey, sourceGlyphs) in bySource) {
      val originalBytes = sourceStringBytes(sourceKey)
      val ranges = allRanges.filter { it.first == sourceKey }
        .map { it.second.copy(insertReplacement = it.first == firstRange.first && it.second.start == firstRange.second.start) }
        .sortedBy { it.start }

      if (ranges.any { it.start < 0 || it.end > originalBytes.size || it.end <= it.start }) {
        throw IllegalArgumentException("The selected PDF glyph byte ranges are inconsistent. The document was not changed.")
      }
      changesByOperator.getOrPut(sourceKey.operatorIndex) { mutableListOf() }.add(
        OperandChange(
          operandIndex = sourceKey.operandIndex,
          arrayElementIndex = sourceKey.arrayElementIndex,
          positionEpoch = sourceGlyphs.first().positionEpoch,
          originalBytes = originalBytes,
          ranges = ranges
        )
      )
    }

    return StreamChanges(
      owner = owner,
      byOperator = changesByOperator.mapValues { it.value.toList() },
      replacementElements = replacementElements
    )
  }

  private fun sourceStringBytes(key: SourceKey): ByteArray {
    val tokens = parseOwner(key.owner)
    val (arguments, _) = argumentsAt(tokens, key.operatorIndex)
    val operand = arguments.getOrNull(key.operandIndex)
      ?: throw IllegalArgumentException("The source PDF text operand is missing.")
    return if (key.arrayElementIndex == null) {
      (operand as? COSString)?.bytes
        ?: throw IllegalArgumentException("The source PDF text operand is not a string.")
    } else {
      val array = operand as? COSArray
        ?: throw IllegalArgumentException("The source PDF TJ array is missing.")
      (array.getObject(key.arrayElementIndex) as? COSString)?.bytes
        ?: throw IllegalArgumentException("The source PDF TJ element is not a string.")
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
    var operatorIndex = 0
    for (token in tokens) {
      if (token is Operator) {
        if (operatorIndex == targetOperatorIndex) return Pair(arguments.toList(), token)
        operatorIndex += 1
        arguments.clear()
      } else if (token is COSBase) {
        arguments.add(token)
      }
    }
    throw IllegalArgumentException("The original PDF text operator could not be found.")
  }

  private fun rewriteOwner(document: PDDocument, owner: Any, changes: StreamChanges) {
    val tokens = parseOwner(owner)
    val output = mutableListOf<Any>()
    val arguments = mutableListOf<COSBase>()
    var operatorIndex = 0

    for (token in tokens) {
      if (token is Operator) {
        val operatorChanges = changes.byOperator[operatorIndex]
        if (operatorChanges.isNullOrEmpty()) {
          output.addAll(arguments)
          output.add(token)
        } else {
          val replacementEpoch = selectedReplacementEpoch(changes)
          val textArray = buildChangedTextArray(
            token.name, arguments, operatorChanges,
            changes.replacementElements, replacementEpoch
          )
          when (token.name) {
            "Tj", "TJ" -> {
              output.add(textArray)
              output.add(Operator.getOperator("TJ"))
            }
            "'" -> {
              output.add(Operator.getOperator("T*"))
              output.add(textArray)
              output.add(Operator.getOperator("TJ"))
            }
            "\"" -> {
              if (arguments.size < 3) {
                throw IllegalArgumentException("The PDF double-quote text operation is malformed.")
              }
              output.add(arguments[0])
              output.add(Operator.getOperator("Tw"))
              output.add(arguments[1])
              output.add(Operator.getOperator("Tc"))
              output.add(Operator.getOperator("T*"))
              output.add(textArray)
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
        val rewritten = PDStream(document)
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

  private fun selectedReplacementEpoch(changes: StreamChanges): Int {
    return changes.byOperator.values.flatten()
      .flatMap { it.ranges }
      .firstOrNull { it.insertReplacement }
      ?.let { range -> range.glyphs.first().positionEpoch }
      ?: throw IllegalArgumentException("The original text insertion point could not be identified.")
  }

  private fun buildChangedTextArray(
    operatorName: String,
    arguments: List<COSBase>,
    changes: List<OperandChange>,
    replacementElements: List<COSBase>,
    replacementEpoch: Int
  ): COSArray {
    val result = COSArray()

    when (operatorName) {
      "Tj", "'" -> {
        val change = changes.singleOrNull()
          ?: throw IllegalArgumentException("This text operator has an ambiguous edit mapping.")
        val original = (arguments.getOrNull(change.operandIndex) as? COSString)?.bytes
          ?: throw IllegalArgumentException("The original PDF text string could not be found.")
        appendRewrittenString(result, original, change, replacementElements, replacementEpoch)
      }
      "\"" -> {
        val change = changes.singleOrNull()
          ?: throw IllegalArgumentException("This text operator has an ambiguous edit mapping.")
        val original = (arguments.getOrNull(change.operandIndex) as? COSString)?.bytes
          ?: throw IllegalArgumentException("The original PDF text string could not be found.")
        appendRewrittenString(result, original, change, replacementElements, replacementEpoch)
      }
      "TJ" -> {
        val operandIndex = changes.first().operandIndex
        val originalArray = arguments.getOrNull(operandIndex) as? COSArray
          ?: throw IllegalArgumentException("The original PDF TJ array could not be found.")
        val byElement = changes.associateBy { it.arrayElementIndex }
        val selectedElements = byElement.keys.filterNotNull()
        val firstSelectedElement = selectedElements.minOrNull()
          ?: throw IllegalArgumentException("The selected PDF text fragments could not be located in the TJ array.")
        val lastSelectedElement = selectedElements.maxOrNull()
          ?: throw IllegalArgumentException("The selected PDF text fragments could not be located in the TJ array.")
        // The insertion epoch's replacement already includes every original
        // TJ gap across the complete line. Later independently positioned
        // epochs keep their own original TJ numbers and receive per-run
        // compensation, so their spacing numbers must remain intact.
        val suppressInternalTjGaps = changes.any { it.positionEpoch == replacementEpoch }
        for (index in 0 until originalArray.size()) {
          val item = originalArray.getObject(index)
          val change = byElement[index]
          if (change == null) {
            val isInternalSelectedGap = suppressInternalTjGaps && item is COSNumber &&
              index > firstSelectedElement && index < lastSelectedElement
            if (item is COSBase && !isInternalSelectedGap) result.add(item)
          } else {
            val bytes = (item as? COSString)?.bytes
              ?: throw IllegalArgumentException("The original PDF TJ element is not a text string.")
            appendRewrittenString(result, bytes, change, replacementElements, replacementEpoch)
          }
        }
      }
      else -> throw IllegalArgumentException("Unsupported text-show operator: $operatorName")
    }
    return result
  }

  private fun appendRewrittenString(
    output: COSArray,
    originalBytes: ByteArray,
    change: OperandChange,
    replacementElements: List<COSBase>,
    replacementEpoch: Int
  ) {
    var cursor = 0
    for (range in change.ranges.sortedBy { it.start }) {
      if (range.start < cursor || range.end > originalBytes.size || range.end <= range.start) {
        throw IllegalArgumentException("The selected PDF text byte ranges overlap or exceed their source string.")
      }
      if (range.start > cursor) {
        output.add(COSString(originalBytes.copyOfRange(cursor, range.start)))
      }

      if (range.insertReplacement && replacementElements.isNotEmpty()) {
        replacementElements.forEach { output.add(it) }
      } else if (replacementElements.isEmpty() || change.positionEpoch != replacementEpoch) {
        // For a deletion, preserve the original advance. For a replacement
        // that spans separately positioned text objects, restore the advance
        // of each later object so any unselected suffix in that object stays
        // at its original position. Runs in the insertion epoch need no
        // compensation because the replacement already spans the whole line.
        appendPositionCompensation(output, range)
      }
      cursor = range.end
    }
    if (cursor < originalBytes.size) {
      output.add(COSString(originalBytes.copyOfRange(cursor, originalBytes.size)))
    }
  }

  private fun appendPositionCompensation(output: COSArray, range: EditRange) {
    val style = range.glyphs.first()
    val removedAdvance = range.glyphs.sumOf { it.advance.toDouble() }.toFloat()
    val denominator = style.fontSize * style.horizontalScaling
    if (abs(denominator) < 0.001f) {
      throw IllegalArgumentException("A selected PDF text run uses zero horizontal scaling.")
    }
    val adjustment = -removedAdvance * 1000f / denominator
    if (abs(adjustment) > 0.01f) output.add(COSFloat(adjustment))
  }

  private fun countFormUses(document: PDDocument, target: Any): Int {
    var count = 0
    for (page in document.pages) {
      count += countFormInResources(page.resources, target, mutableSetOf())
    }
    return count
  }

  private fun countFormInResources(
    resources: PDResources?,
    target: Any,
    path: MutableSet<Any>
  ): Int {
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

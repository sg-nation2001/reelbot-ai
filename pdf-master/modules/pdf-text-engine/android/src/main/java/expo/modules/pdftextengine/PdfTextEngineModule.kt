package expo.modules.pdftextengine

import android.net.Uri
import com.tom_roush.pdfbox.android.PDFBoxResourceLoader
import com.tom_roush.pdfbox.cos.COSArray
import com.tom_roush.pdfbox.cos.COSFloat
import com.tom_roush.pdfbox.cos.COSName
import com.tom_roush.pdfbox.cos.COSString
import com.tom_roush.pdfbox.contentstream.operator.Operator
import com.tom_roush.pdfbox.pdfparser.PDFStreamParser
import com.tom_roush.pdfbox.pdfwriter.ContentStreamWriter
import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.pdmodel.common.PDStream
import com.tom_roush.pdfbox.pdmodel.font.PDFont
import com.tom_roush.pdfbox.text.PDFTextStripper
import com.tom_roush.pdfbox.text.TextPosition
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition
import java.io.ByteArrayInputStream
import java.io.File
import java.util.Locale
import kotlin.math.max
import kotlin.math.min

class PdfTextEngineModule : Module() {
  override fun definition() = ModuleDefinition {
    Name("SGPdfTextEngine")

    AsyncFunction("extractPageText") { uri: String, pageNumber: Int ->
      extractPage(uri, pageNumber)
    }

    AsyncFunction("findText") { uri: String, query: String ->
      findTextInDocument(uri, query)
    }

    AsyncFunction("replaceTextBlock") { sourceUri: String, outputUri: String, pageNumber: Int, originalText: String, replacementText: String, occurrenceIndex: Int ->
      replaceTextBlockInDocument(sourceUri, outputUri, pageNumber, originalText, replacementText, occurrenceIndex)
    }
  }

  private fun pdfFile(uri: String): File {
    val parsed = Uri.parse(uri)
    val path = if (parsed.scheme == "file") parsed.path else uri
    val file = File(path ?: uri)
    if (!file.exists() || !file.isFile) throw IllegalArgumentException("The selected PDF file cannot be found.")
    return file
  }

  private fun initializePdfBox() {
    val context = appContext.reactContext?.applicationContext
      ?: appContext.currentActivity?.applicationContext
      ?: throw IllegalStateException("Android context is not available.")
    PDFBoxResourceLoader.init(context)
  }

  private inner class PositionStripper : PDFTextStripper() {
    val blocks = mutableListOf<Map<String, Any>>()

    override fun writeString(text: String, textPositions: MutableList<TextPosition>) {
      val cleanText = text.replace("\\u0000", "").trim()
      if (cleanText.isEmpty() || textPositions.isEmpty()) return

      var left = Float.MAX_VALUE
      var top = Float.MAX_VALUE
      var right = 0f
      var bottom = 0f
      var sizeTotal = 0f
      var sizeCount = 0
      val names = mutableListOf<String>()
      for (position in textPositions) {
        val x = position.xDirAdj
        val y = position.yDirAdj
        val width = position.widthDirAdj
        val height = position.heightDir
        left = min(left, x)
        top = min(top, y - height)
        right = max(right, x + width)
        bottom = max(bottom, y)
        sizeTotal += position.fontSizeInPt
        sizeCount += 1
        val fontName = position.font?.name
        if (!fontName.isNullOrBlank()) names.add(fontName)
      }
      if (left == Float.MAX_VALUE || right <= left || bottom <= top) return

      val fontName = names.groupingBy { it }.eachCount().maxByOrNull { it.value }?.key ?: "Helvetica"
      val normalized = fontName.lowercase(Locale.ROOT)
      blocks.add(
        mapOf(
          "text" to cleanText,
          "x" to left.toDouble(),
          "y" to max(0f, top).toDouble(),
          "width" to (right - left).toDouble(),
          "height" to (bottom - max(0f, top)).toDouble(),
          "fontSize" to (if (sizeCount > 0) sizeTotal / sizeCount else 12f).toDouble(),
          "fontName" to fontName,
          "fontFamily" to when {
            normalized.contains("times") -> "TimesRoman"
            normalized.contains("courier") -> "Courier"
            else -> "Helvetica"
          },
          "bold" to (normalized.contains("bold") || normalized.contains("black") || normalized.contains("demi")),
          "italic" to (normalized.contains("italic") || normalized.contains("oblique"))
        )
      )
    }
  }


  /**
   * Replaces the selected text inside the original page content stream.
   *
   * The original PDF font resource, size, colour, text rendering mode, character spacing,
   * word spacing and text matrix remain in place. A TJ compensation is inserted so text
   * that follows the edited run keeps its original starting position.
   *
   * This deliberately supports unambiguous text strings in Tj/TJ operators only. PDFs
   * assembled from glyph outlines, scanned pages, form XObjects, or highly fragmented
   * text runs are rejected rather than being covered with a white rectangle or redrawn
   * in a different font.
   */
  private data class TextCandidate(
    val operandIndex: Int,
    val operatorIndex: Int,
    val arrayElementIndex: Int?,
    val decodedText: String,
    val matchStart: Int,
    val font: PDFont,
    val sourceString: COSString
  )

  private fun decodePdfString(font: PDFont, bytes: ByteArray): String {
    val input = ByteArrayInputStream(bytes)
    val output = StringBuilder()
    while (input.available() > 0) {
      val code = font.readCode(input)
      val unicode = font.toUnicode(code)
      if (unicode != null) output.append(unicode)
    }
    return output.toString()
  }

  private fun measureEncodedText(font: PDFont, bytes: ByteArray): Float {
    val input = ByteArrayInputStream(bytes)
    var width = 0f
    while (input.available() > 0) {
      val code = font.readCode(input)
      width += font.getWidth(code)
    }
    return width
  }

  private fun replaceTextBlockInDocument(
    sourceUri: String,
    outputUri: String,
    pageNumber: Int,
    originalText: String,
    replacementText: String,
    occurrenceIndex: Int
  ): String {
    val searchText = originalText.trim()
    if (searchText.isEmpty()) throw IllegalArgumentException("Select a text line before editing it.")
    initializePdfBox()

    val source = pdfFile(sourceUri)
    val destinationUri = Uri.parse(outputUri)
    val destination = File(destinationUri.path ?: outputUri)
    if (source.absolutePath == destination.absolutePath) {
      throw IllegalArgumentException("The edited PDF must be saved as a new copy.")
    }
    destination.parentFile?.let { if (!it.exists() && !it.mkdirs()) throw IllegalStateException("Could not create the PDF output folder.") }

    PDDocument.load(source).use { document ->
      if (pageNumber < 1 || pageNumber > document.numberOfPages) {
        throw IllegalArgumentException("Page $pageNumber does not exist in this PDF.")
      }

      val page = document.getPage(pageNumber - 1)
      val parser = PDFStreamParser(page)
      parser.parse()
      val tokens = parser.tokens.toMutableList()
      val candidates = mutableListOf<TextCandidate>()
      var activeFont: PDFont? = null
      val fontStateStack = mutableListOf<PDFont?>()

      for (index in tokens.indices) {
        val token = tokens[index]
        if (token !is Operator) continue

        if (token.name == "q") {
          fontStateStack.add(activeFont)
          continue
        }
        if (token.name == "Q") {
          if (fontStateStack.isNotEmpty()) activeFont = fontStateStack.removeAt(fontStateStack.lastIndex)
          continue
        }
        if (token.name == "Tf") {
          val resourceName = tokens.getOrNull(index - 2) as? COSName
          activeFont = if (resourceName != null) page.resources?.getFont(resourceName) else null
          continue
        }

        val font = activeFont ?: continue
        if (token.name == "Tj" && index >= 1) {
          val sourceString = tokens[index - 1] as? COSString ?: continue
          val decoded = try { decodePdfString(font, sourceString.bytes) } catch (_: Exception) { continue }
          val start = decoded.indexOf(searchText)
          if (start >= 0) {
            if (decoded.indexOf(searchText, start + searchText.length) >= 0) {
              throw IllegalArgumentException("This line contains the same text more than once. Select a smaller text run to avoid changing the wrong occurrence.")
            }
            candidates.add(TextCandidate(index - 1, index, null, decoded, start, font, sourceString))
          }
        } else if (token.name == "TJ" && index >= 1) {
          val array = tokens[index - 1] as? COSArray ?: continue
          for (elementIndex in 0 until array.size()) {
            val sourceString = array.getObject(elementIndex) as? COSString ?: continue
            val decoded = try { decodePdfString(font, sourceString.bytes) } catch (_: Exception) { continue }
            val start = decoded.indexOf(searchText)
            if (start >= 0) {
              if (decoded.indexOf(searchText, start + searchText.length) >= 0) {
                throw IllegalArgumentException("This line contains the same text more than once. Select a smaller text run to avoid changing the wrong occurrence.")
              }
              candidates.add(TextCandidate(index - 1, index, elementIndex, decoded, start, font, sourceString))
            }
          }
        }
      }

      if (candidates.isEmpty()) {
        throw IllegalArgumentException(
          "This PDF stores the selected line in a layout that cannot be safely edited as one text run. Try another line. Scanned pages and text converted to shapes are not directly editable."
        )
      }
      // Text extraction is sorted by visual reading order, while PDF content
      // operators are stored in stream order. Those indexes are not interchangeable.
      // Until glyph-to-operator geometry mapping is available, editing is permitted
      // only when the selected text maps to exactly one unambiguous PDF string.
      // This prevents a repeated label elsewhere on the page from being overwritten.
      if (candidates.size != 1) {
        throw IllegalArgumentException(
          "This text appears in more than one PDF text operation, so its exact position cannot yet be identified safely. Select a more specific text line."
        )
      }
      if (occurrenceIndex < 0) {
        throw IllegalArgumentException("The selected text position is invalid. Tap the text again.")
      }

      val candidate = candidates.single()
      val newDecoded = candidate.decodedText.replaceRange(
        candidate.matchStart,
        candidate.matchStart + searchText.length,
        replacementText
      )
      val newBytes = try {
        candidate.font.encode(newDecoded)
      } catch (error: Exception) {
        throw IllegalArgumentException(
          "The original embedded font cannot encode one or more replacement characters. Use characters supported by this PDF font.",
          error
        )
      }
      val widthDifference = measureEncodedText(candidate.font, newBytes) -
        measureEncodedText(candidate.font, candidate.sourceString.bytes)
      val compensation = if (kotlin.math.abs(widthDifference) < 0.01f) 0f else widthDifference

      if (candidate.arrayElementIndex == null) {
        val replacementArray = COSArray()
        replacementArray.add(COSString(newBytes))
        if (compensation != 0f) replacementArray.add(COSFloat(compensation))
        tokens[candidate.operandIndex] = replacementArray
        tokens[candidate.operatorIndex] = Operator.getOperator("TJ")
      } else {
        val originalArray = tokens[candidate.operandIndex] as COSArray
        val replacementArray = COSArray()
        for (elementIndex in 0 until originalArray.size()) {
          if (elementIndex == candidate.arrayElementIndex) {
            replacementArray.add(COSString(newBytes))
            if (compensation != 0f) replacementArray.add(COSFloat(compensation))
          } else {
            replacementArray.add(originalArray.get(elementIndex))
          }
        }
        tokens[candidate.operandIndex] = replacementArray
      }

      val rewrittenContent = PDStream(document)
      rewrittenContent.createOutputStream().use { output ->
        ContentStreamWriter(output).writeTokens(tokens)
      }
      page.setContents(rewrittenContent)
      val temporary = File(destination.parentFile, destination.name + ".validating")
      if (temporary.exists()) temporary.delete()
      try {
        document.save(temporary)
        // Re-open the produced file before exposing it to the app. A successful
        // write alone is not enough: malformed streams or unsupported encodings
        // must never replace the user's working document.
        PDDocument.load(temporary).use { checkDocument ->
          if (checkDocument.numberOfPages != document.numberOfPages) {
            throw IllegalStateException("The edited PDF failed page-count validation.")
          }
          val checkPage = checkDocument.getPage(pageNumber - 1)
          val stripper = PDFTextStripper()
          stripper.startPage = pageNumber
          stripper.endPage = pageNumber
          val savedText = stripper.getText(checkDocument)
          if (replacementText.isNotEmpty() && !savedText.contains(replacementText)) {
            throw IllegalStateException("The edited text could not be verified in the saved PDF. The original file was left unchanged.")
          }
          if (replacementText.isEmpty() && savedText.contains(searchText)) {
            throw IllegalStateException("The text removal could not be verified. The original file was left unchanged.")
          }
        }
        if (destination.exists() && !destination.delete()) {
          throw IllegalStateException("Could not replace the temporary edited PDF.")
        }
        if (!temporary.renameTo(destination)) {
          throw IllegalStateException("Could not finalize the validated edited PDF.")
        }
      } catch (error: Exception) {
        temporary.delete()
        throw error
      }
    }

    return destination.absolutePath
  }

  private fun extractPage(uri: String, pageNumber: Int): Map<String, Any> {
    initializePdfBox()
    PDDocument.load(pdfFile(uri)).use { document ->
      if (pageNumber < 1 || pageNumber > document.numberOfPages) {
        throw IllegalArgumentException("Page $pageNumber does not exist in this PDF.")
      }
      val page = document.getPage(pageNumber - 1)
      val media = page.mediaBox
      val stripper = PositionStripper()
      stripper.sortByPosition = true
      stripper.startPage = pageNumber
      stripper.endPage = pageNumber
      stripper.getText(document)
      return mapOf(
        "pageNumber" to pageNumber,
        "pageWidth" to media.width.toDouble(),
        "pageHeight" to media.height.toDouble(),
        "blocks" to stripper.blocks
      )
    }
  }

  private fun findTextInDocument(uri: String, query: String): List<Map<String, Any>> {
    val term = query.trim()
    if (term.isEmpty()) throw IllegalArgumentException("Enter text to find.")
    initializePdfBox()
    val results = mutableListOf<Map<String, Any>>()
    PDDocument.load(pdfFile(uri)).use { document ->
      for (pageNumber in 1..document.numberOfPages) {
        val page = document.getPage(pageNumber - 1)
        val media = page.mediaBox
        val stripper = PositionStripper()
        stripper.sortByPosition = true
        stripper.startPage = pageNumber
        stripper.endPage = pageNumber
        stripper.getText(document)
        for (block in stripper.blocks) {
          val text = block["text"] as? String ?: continue
          if (text.contains(term, ignoreCase = true)) {
            val result = HashMap(block)
            result["pageNumber"] = pageNumber
            result["pageWidth"] = media.width.toDouble()
            result["pageHeight"] = media.height.toDouble()
            results.add(result)
          }
        }
      }
    }
    return results
  }
}

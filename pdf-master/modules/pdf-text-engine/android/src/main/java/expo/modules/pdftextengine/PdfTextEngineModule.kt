package expo.modules.pdftextengine

import android.net.Uri
import com.tom_roush.pdfbox.android.PDFBoxResourceLoader
import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.pdmodel.common.PDStream
import com.tom_roush.pdfbox.text.PDFTextStripper
import com.tom_roush.pdfbox.text.TextPosition
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition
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

    AsyncFunction("replaceTextBlock") { sourceUri: String, outputUri: String, pageNumber: Int, originalText: String, replacementText: String, x: Double, y: Double, width: Double, height: Double ->
      replaceTextBlockInDocument(sourceUri, outputUri, pageNumber, originalText, replacementText, x, y, width, height)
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
      val cleanText = text.replace("\u0000", "").trim()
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


  private fun replaceTextBlockInDocument(
    sourceUri: String,
    outputUri: String,
    pageNumber: Int,
    originalText: String,
    replacementText: String,
    x: Double,
    y: Double,
    width: Double,
    height: Double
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

      PdfInlineTextEngine.replace(
        document,
        pageNumber,
        searchText,
        replacementText,
        x,
        y,
        width,
        height
      )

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

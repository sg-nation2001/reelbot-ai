package expo.modules.pdftextengine

import android.net.Uri
import com.tom_roush.pdfbox.android.PDFBoxResourceLoader
import com.tom_roush.pdfbox.pdmodel.PDDocument
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition
import java.io.File

class PdfTextEngineModule : Module() {
  override fun definition() = ModuleDefinition {
    Name("SGPdfTextEngine")

    AsyncFunction("extractPageText") { uri: String, pageNumber: Int ->
      extractPage(uri, pageNumber)
    }

    AsyncFunction("findText") { uri: String, query: String ->
      findTextInDocument(uri, query)
    }

    AsyncFunction("replaceTextBlock") { sourceUri: String, outputUri: String, options: Map<String, Any> ->
      val pageNumber = (options["pageNumber"] as? Number)?.toInt()
        ?: throw IllegalArgumentException("A valid page number is required.")
      val originalText = options["originalText"] as? String
        ?: throw IllegalArgumentException("The original text is required.")
      val replacementText = options["replacementText"] as? String
        ?: throw IllegalArgumentException("The replacement text is required.")
      val x = (options["x"] as? Number)?.toDouble()
        ?: throw IllegalArgumentException("A valid text position is required.")
      val y = (options["y"] as? Number)?.toDouble()
        ?: throw IllegalArgumentException("A valid text position is required.")
      val width = (options["width"] as? Number)?.toDouble()
        ?: throw IllegalArgumentException("A valid text width is required.")
      val height = (options["height"] as? Number)?.toDouble()
        ?: throw IllegalArgumentException("A valid text height is required.")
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
    if (!listOf(x, y, width, height).all { it.isFinite() } ||
      x < 0.0 || y < 0.0 || width <= 0.0 || height <= 0.0) {
      throw IllegalArgumentException("The selected text position is invalid. Tap the text again.")
    }
    initializePdfBox()

    val source = pdfFile(sourceUri)
    val output = Uri.parse(outputUri)
    val destination = File(output.path ?: outputUri)
    if (source.absolutePath == destination.absolutePath) {
      throw IllegalArgumentException("The edited PDF must be saved as a new copy.")
    }
    destination.parentFile?.let {
      if (!it.exists() && !it.mkdirs()) {
        throw IllegalStateException("Could not create the PDF output folder.")
      }
    }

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
      if (temporary.exists() && !temporary.delete()) {
        throw IllegalStateException("Could not clear an earlier temporary PDF output.")
      }
      try {
        document.save(temporary)
        PDDocument.load(temporary).use { checkDocument ->
          if (checkDocument.numberOfPages != document.numberOfPages) {
            throw IllegalStateException("The edited PDF failed page-count validation.")
          }

          val pageData = PdfInlineTextEngine.extractPage(checkDocument, pageNumber)
          @Suppress("UNCHECKED_CAST")
          val blocks = pageData["blocks"] as? List<Map<String, Any>> ?: emptyList()
          val nearText = blocks.filter { block ->
            val bx = (block["x"] as? Number)?.toDouble() ?: return@filter false
            val by = (block["y"] as? Number)?.toDouble() ?: return@filter false
            val bw = (block["width"] as? Number)?.toDouble() ?: return@filter false
            val bh = (block["height"] as? Number)?.toDouble() ?: return@filter false
            bx <= x + width + 5.0 && bx + bw >= x - 5.0 &&
              by <= y + height + 5.0 && by + bh >= y - 5.0
          }.joinToString(" ") { it["text"] as? String ?: "" }

          fun normalized(value: String) =
            value.filterNot { it.isWhitespace() || it == '\u00ad' || it == '\u200b' }

          if (replacementText.isNotEmpty() &&
            !normalized(nearText).contains(normalized(replacementText))) {
            throw IllegalStateException(
              "The edited text could not be verified at its original position. The original file was left unchanged."
            )
          }
          if (replacementText.isEmpty() && normalized(nearText).contains(normalized(searchText))) {
            throw IllegalStateException(
              "The selected text removal could not be verified at its original position. The original file was left unchanged."
            )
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
      return PdfInlineTextEngine.extractPage(document, pageNumber)
    }
  }

  private fun findTextInDocument(uri: String, query: String): List<Map<String, Any>> {
    val term = query.trim()
    if (term.isEmpty()) throw IllegalArgumentException("Enter text to find.")
    initializePdfBox()
    val results = mutableListOf<Map<String, Any>>()
    PDDocument.load(pdfFile(uri)).use { document ->
      for (pageNumber in 1..document.numberOfPages) {
        val pageData = PdfInlineTextEngine.extractPage(document, pageNumber)
        @Suppress("UNCHECKED_CAST")
        val blocks = pageData["blocks"] as? List<Map<String, Any>> ?: emptyList()
        for (block in blocks) {
          val text = block["text"] as? String ?: continue
          if (text.contains(term, ignoreCase = true)) {
            val result = HashMap(block)
            result["pageNumber"] = pageNumber
            result["pageWidth"] = pageData["pageWidth"] as Double
            result["pageHeight"] = pageData["pageHeight"] as Double
            results.add(result)
          }
        }
      }
    }
    return results
  }
}

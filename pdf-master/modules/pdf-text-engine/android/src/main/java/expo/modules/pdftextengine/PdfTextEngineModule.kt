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

package expo.modules.pdftextengine

import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.pdmodel.PDPage
import com.tom_roush.pdfbox.pdmodel.PDPageContentStream
import com.tom_roush.pdfbox.pdmodel.font.PDType1Font
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class PdfInlineTextEngineTest {
  private fun createFragmentedLine(): PDDocument {
    val document = PDDocument()
    val page = PDPage()
    document.addPage(page)
    PDPageContentStream(document, page).use { stream ->
      stream.beginText()
      stream.setFont(PDType1Font.HELVETICA, 12f)
      stream.newLineAtOffset(72f, 720f)
      // The visible line is deliberately split across independent Tj operators.
      stream.showText("Salary ")
      stream.showText("statement")
      stream.endText()
    }
    return document
  }

  private fun onlyBlock(document: PDDocument): Map<String, Any> {
    val page = PdfInlineTextEngine.extractPage(document, 1)
    @Suppress("UNCHECKED_CAST")
    val blocks = page["blocks"] as List<Map<String, Any>>
    return blocks.single { (it["text"] as String).replace(" ", "") == "Salarystatement" }
  }

  @Test
  fun replacesTextAcrossSeparateTextShowOperators() {
    createFragmentedLine().use { document ->
      val block = onlyBlock(document)
      PdfInlineTextEngine.replace(
        document, 1, block["text"] as String, "Income statement",
        block["x"] as Double, block["y"] as Double,
        block["width"] as Double, block["height"] as Double
      )
      val edited = PdfInlineTextEngine.extractPage(document, 1)
      @Suppress("UNCHECKED_CAST")
      val blocks = edited["blocks"] as List<Map<String, Any>>
      assertTrue(blocks.any { (it["text"] as String).replace(" ", "") == "Incomestatement" })
      assertTrue(blocks.none { (it["text"] as String).replace(" ", "") == "Salarystatement" })
    }
  }

  @Test
  fun preservesPageCountWhenReplacingFragmentedText() {
    createFragmentedLine().use { document ->
      val block = onlyBlock(document)
      PdfInlineTextEngine.replace(
        document, 1, block["text"] as String, "Pay statement",
        block["x"] as Double, block["y"] as Double,
        block["width"] as Double, block["height"] as Double
      )
      assertEquals(1, document.numberOfPages)
    }
  }

  @Test
  fun rejectsSelectionThatDoesNotMatchGlyphText() {
    createFragmentedLine().use { document ->
      val block = onlyBlock(document)
      try {
        PdfInlineTextEngine.replace(
          document, 1, "Different line", "Replacement",
          block["x"] as Double, block["y"] as Double,
          block["width"] as Double, block["height"] as Double
        )
        throw AssertionError("A mismatched selection must be rejected.")
      } catch (expected: IllegalArgumentException) {
        assertTrue(expected.message?.contains("matched") == true)
      }
    }
  }
}

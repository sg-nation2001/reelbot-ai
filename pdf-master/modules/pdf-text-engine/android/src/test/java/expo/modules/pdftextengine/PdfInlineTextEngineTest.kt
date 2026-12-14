package expo.modules.pdftextengine

import com.tom_roush.pdfbox.android.PDFBoxResourceLoader
import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.pdmodel.PDPage
import com.tom_roush.pdfbox.pdmodel.PDPageContentStream
import com.tom_roush.pdfbox.pdmodel.font.PDType1Font
import com.tom_roush.pdfbox.util.Matrix
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import kotlin.math.abs

@RunWith(RobolectricTestRunner::class)
class PdfInlineTextEngineTest {
  @Before
  fun initializePdfBoxResources() {
    PDFBoxResourceLoader.init(RuntimeEnvironment.getApplication())
  }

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

  /**
   * Builds one plain line from separately positioned text objects and follows
   * it with differently styled text in the second object's text matrix. The
   * editor must clear both selected plain runs but leave the bold suffix at
   * precisely its original x-position.
   */
  private fun createPositionSplitLineWithFollowingText(): PDDocument {
    val document = PDDocument()
    val page = PDPage()
    document.addPage(page)
    PDPageContentStream(document, page).use { stream ->
      stream.beginText()
      stream.setFont(PDType1Font.HELVETICA, 12f)
      stream.setTextMatrix(Matrix.getTranslateInstance(72f, 720f))
      stream.showText("Salary")
      val salaryWidth = PDType1Font.HELVETICA.getStringWidth("Salary") * 12f / 1000f
      stream.setTextMatrix(Matrix.getTranslateInstance(72f + salaryWidth, 720f))
      stream.showText(" statement")
      // A font change separates this run from the selected plain text without
      // resetting the text matrix. It should remain at its original position.
      stream.setFont(PDType1Font.HELVETICA_BOLD, 12f)
      stream.showText("TOTAL")
      stream.endText()
    }
    return document
  }

  private fun pageBlocks(document: PDDocument): List<Map<String, Any>> {
    val page = PdfInlineTextEngine.extractPage(document, 1)
    @Suppress("UNCHECKED_CAST")
    return page["blocks"] as List<Map<String, Any>>
  }

  private fun onlySalaryBlock(document: PDDocument): Map<String, Any> {
    return pageBlocks(document).single {
      (it["text"] as String).replace(" ", "") == "Salarystatement"
    }
  }

  @Test
  fun replacesTextAcrossSeparateTextShowOperators() {
    createFragmentedLine().use { document ->
      val block = onlySalaryBlock(document)
      PdfInlineTextEngine.replace(
        document, 1, block["text"] as String, "Income statement",
        block["x"] as Double, block["y"] as Double,
        block["width"] as Double, block["height"] as Double
      )
      val edited = pageBlocks(document)
      assertTrue(edited.any { (it["text"] as String).replace(" ", "") == "Incomestatement" })
      assertTrue(edited.none { (it["text"] as String).replace(" ", "") == "Salarystatement" })
    }
  }

  @Test
  fun replacementSurvivesSaveAndReload() {
    createFragmentedLine().use { document ->
      val block = onlySalaryBlock(document)
      PdfInlineTextEngine.replace(
        document, 1, block["text"] as String, "Pay statement",
        block["x"] as Double, block["y"] as Double,
        block["width"] as Double, block["height"] as Double
      )

      val bytes = ByteArrayOutputStream().use { output ->
        document.save(output)
        output.toByteArray()
      }
      PDDocument.load(ByteArrayInputStream(bytes)).use { reopened ->
        assertEquals(1, reopened.numberOfPages)
        assertTrue(
          pageBlocks(reopened).any {
            (it["text"] as String).replace(" ", "") == "Paystatement"
          }
        )
        assertTrue(
          pageBlocks(reopened).none {
            (it["text"] as String).replace(" ", "") == "Salarystatement"
          }
        )
      }
    }
  }

  @Test
  fun replacementAcrossSeparateTextMatricesPreservesFollowingStyledText() {
    createPositionSplitLineWithFollowingText().use { document ->
      val blocksBefore = pageBlocks(document)
      val salary = blocksBefore.single {
        (it["text"] as String).replace(" ", "") == "Salarystatement"
      }
      val totalBefore = blocksBefore.single { (it["text"] as String).trim() == "TOTAL" }
      val originalTotalX = totalBefore["x"] as Double

      PdfInlineTextEngine.replace(
        document, 1, salary["text"] as String, "Income report",
        salary["x"] as Double, salary["y"] as Double,
        salary["width"] as Double, salary["height"] as Double
      )

      val blocksAfter = pageBlocks(document)
      assertTrue(blocksAfter.any {
        (it["text"] as String).replace(" ", "") == "Incomereport"
      })
      assertTrue(blocksAfter.none {
        (it["text"] as String).replace(" ", "") == "Salarystatement"
      })
      val totalAfter = blocksAfter.single { (it["text"] as String).trim() == "TOTAL" }
      assertTrue(
        "The unselected bold suffix moved from $originalTotalX to ${totalAfter["x"]}",
        abs((totalAfter["x"] as Double) - originalTotalX) < 1.0
      )
    }
  }

  @Test
  fun preservesPageCountWhenReplacingFragmentedText() {
    createFragmentedLine().use { document ->
      val block = onlySalaryBlock(document)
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
      val block = onlySalaryBlock(document)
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

/* eslint-disable @typescript-eslint/no-require-imports */

/**
 * Extracts text from a PDF buffer using pdf-parse.
 * Uses require() because pdf-parse is a CommonJS module.
 */
export async function extractTextFromPdf(buffer: Buffer): Promise<string> {
  try {
    console.log("[PDF] Iniciando extração de texto...");
    const pdfParse = require("pdf-parse");
    const data = await pdfParse(buffer);
    const text = (data.text || "").trim();
    console.log("[PDF] Texto extraído, tamanho:", text.length);
    return text; // Return even if empty — user can fill manually
  } catch (error) {
    console.error("[PDF] Erro ao processar PDF:", error);
    // Return empty string instead of throwing
    return "";
  }
}

/**
 * Extracts text from a file buffer based on MIME type.
 * Routes to OCR for images and pdf-parse for PDFs.
 * NEVER throws — returns empty string on failure so user can fill fields manually.
 */
export async function extractTextFromFile(
  buffer: Buffer,
  mimeType: string
): Promise<string> {
  console.log("[Extract] Tipo:", mimeType, "Tamanho:", buffer.length);

  try {
    if (mimeType === "application/pdf") {
      return await extractTextFromPdf(buffer);
    }

    if (mimeType.startsWith("image/")) {
      const { extractTextFromImage } = await import("./ocr");
      return await extractTextFromImage(buffer, mimeType);
    }

    console.warn("[Extract] Tipo não suportado:", mimeType);
    return "";
  } catch (error) {
    console.error("[Extract] Erro geral:", error);
    return "";
  }
}

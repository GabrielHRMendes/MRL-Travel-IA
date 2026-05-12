/* eslint-disable @typescript-eslint/no-require-imports, @typescript-eslint/no-explicit-any */
import path from "path";

/**
 * Extracts text from an image buffer using Tesseract.js OCR.
 * Uses createWorker with explicit paths to work inside Next.js Turbopack.
 */
export async function extractTextFromImage(
  buffer: Buffer,
  mimeType: string
): Promise<string> {
  let worker: any = null;

  try {
    console.log("[OCR] Iniciando Tesseract.js v7...");
    console.log("[OCR] Buffer size:", buffer.length, "MIME:", mimeType);

    const Tesseract = require("tesseract.js");

    // Resolve paths relative to project root so Turbopack doesn't rewrite them
    const projectRoot = process.cwd();
    const workerBlobURL = path.join(
      projectRoot, "node_modules", "tesseract.js", "src", "worker-script", "node", "index.js"
    );

    console.log("[OCR] Project root:", projectRoot);

    // Create worker with explicit paths
    worker = await Tesseract.createWorker("por", undefined, {
      workerBlobURL,
      cacheMethod: "none",
      logger: (info: { status: string; progress: number }) => {
        if (info.status === "recognizing text") {
          console.log("[OCR] Progresso:", Math.round(info.progress * 100) + "%");
        }
      },
    });

    // OCR with timeout
    const ocrPromise = worker.recognize(buffer);

    const timeoutPromise = new Promise<never>((_, reject) => {
      setTimeout(() => reject(new Error("OCR_TIMEOUT")), 30000);
    });

    const result: any = await Promise.race([ocrPromise, timeoutPromise]);

    const text = (result?.data?.text || "").trim();
    console.log("[OCR] Texto extraído, tamanho:", text.length);

    return text;
  } catch (error) {
    const msg = error instanceof Error ? error.message : String(error);
    console.error("[OCR] Erro:", msg);

    if (msg === "OCR_TIMEOUT") {
      console.warn("[OCR] Timeout atingido. Retornando texto vazio.");
    } else {
      console.warn("[OCR] Falha no OCR. Retornando texto vazio para preenchimento manual.");
    }

    return "";
  } finally {
    // Always terminate worker to free resources
    try {
      if (worker && typeof worker.terminate === "function") {
        await worker.terminate();
        console.log("[OCR] Worker encerrado.");
      }
    } catch {
      // Ignore termination errors
    }
  }
}

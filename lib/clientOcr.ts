import { createWorker } from "tesseract.js";

export async function extractTextFromImageClient(file: File): Promise<string> {
  let worker: Awaited<ReturnType<typeof createWorker>> | null = null;

  try {
    worker = await createWorker("por+eng");
    const result = await worker.recognize(file);

    return result?.data?.text || "";
  } catch (error) {
    console.error("Erro no OCR client-side:", error);
    throw new Error(
      "Não foi possível ler a imagem automaticamente. Preencha os campos manualmente."
    );
  } finally {
    if (worker) {
      await worker.terminate();
    }
  }
}

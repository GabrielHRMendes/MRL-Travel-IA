import { toBlob, toPng } from "html-to-image";
import jsPDF from "jspdf";

async function waitForFonts() {
  await document.fonts?.ready;
}

function getExportOptions(element: HTMLElement) {
  return {
    cacheBust: true,
    pixelRatio: 2,
    backgroundColor: "#ffffff",
    width: element.scrollWidth,
    height: element.scrollHeight,
    style: {
      transform: "none",
      overflow: "visible",
    },
  };
}

export async function exportElementAsPng(
  element: HTMLElement,
  filename: string
) {
  await waitForFonts();

  const dataUrl = await toPng(element, getExportOptions(element));

  const link = document.createElement("a");
  link.download = filename;
  link.href = dataUrl;
  link.click();
}

export async function exportElementAsPdf(
  element: HTMLElement,
  filename: string
) {
  await waitForFonts();

  const dataUrl = await toPng(element, getExportOptions(element));

  const image = new Image();
  const imageLoaded = new Promise<void>((resolve, reject) => {
    image.onload = () => resolve();
    image.onerror = reject;
  });
  image.src = dataUrl;

  await imageLoaded;

  const pdf = new jsPDF({
    orientation: image.width >= image.height ? "landscape" : "portrait",
    unit: "px",
    format: [image.width, image.height],
  });

  pdf.addImage(dataUrl, "PNG", 0, 0, image.width, image.height);
  pdf.save(filename);
}

export async function copyElementAsImage(element: HTMLElement) {
  await waitForFonts();

  const blob = await toBlob(element, getExportOptions(element));

  if (!blob) {
    throw new Error("Não foi possível gerar a imagem da proposta.");
  }

  if (!navigator.clipboard || !window.ClipboardItem) {
    throw new Error(
      "Seu navegador não permite copiar imagem automaticamente. Use o botão Baixar PNG."
    );
  }

  await navigator.clipboard.write([
    new ClipboardItem({
      [blob.type]: blob,
    }),
  ]);
}

export async function copyTextToClipboard(text: string) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text);
    return;
  }

  const textarea = document.createElement("textarea");
  textarea.value = text;
  textarea.style.position = "fixed";
  textarea.style.left = "-9999px";
  document.body.appendChild(textarea);
  textarea.select();
  document.execCommand("copy");
  document.body.removeChild(textarea);
}

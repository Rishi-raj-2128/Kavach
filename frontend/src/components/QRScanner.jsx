import { useRef, useState } from "react";
import jsQR from "jsqr";
import { Upload } from "lucide-react";

// Decode entirely in the browser: the image never leaves the device; only the decoded text is sent for analysis.
function tryDecode(img, size, mode, pad = false) {
  // pad=true: add a white quiet-zone border and allow crisp (nearest-neighbour) up-scaling of tiny / tightly-cropped codes
  const scale = Math.min(pad ? 4 : 1, size / Math.max(img.width, img.height));
  const iw = Math.max(1, Math.round(img.width * scale)), ih = Math.max(1, Math.round(img.height * scale));
  const m = pad ? Math.round(Math.max(iw, ih) * 0.08) + 8 : 0;
  const w = iw + 2 * m, h = ih + 2 * m;
  const canvas = document.createElement("canvas"); canvas.width = w; canvas.height = h;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.imageSmoothingEnabled = scale < 1;
  if (pad) { ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, w, h); }
  ctx.drawImage(img, m, m, iw, ih);
  const data = ctx.getImageData(0, 0, w, h);
  if (mode !== "raw") {
    const px = data.data; let min = 255, max = 0; const gray = new Uint8Array(w * h);
    for (let i = 0, j = 0; i < px.length; i += 4, j++) { const g = 0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2]; gray[j] = g; if (g < min) min = g; if (g > max) max = g; }
    const range = Math.max(1, max - min);
    for (let i = 0, j = 0; i < px.length; i += 4, j++) {
      let v = ((gray[j] - min) / range) * 255;                      // contrast stretch
      if (mode === "threshold") v = v > 128 ? 255 : 0;               // hard binarise
      px[i] = px[i + 1] = px[i + 2] = v; px[i + 3] = 255;
    }
  }
  return jsQR(data.data, w, h, { inversionAttempts: "attemptBoth" });
}

export function decodeImage(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file); const img = new Image();
    img.onload = () => {
      URL.revokeObjectURL(url);
      for (const size of [1024, 640, 1600]) for (const mode of ["raw", "gray", "threshold"]) {
        const r = tryDecode(img, size, mode); if (r?.data) return resolve(r.data);
      }
      for (const size of [1024, 640]) for (const mode of ["raw", "gray", "threshold"]) {
        const r = tryDecode(img, size, mode, true); if (r?.data) return resolve(r.data);
      }
      reject(new Error("Couldn't read a QR code from this image. It may be blurry, cut off, a sample/placeholder graphic (stock images are often non-working), or not a QR code. Try a clear, full-size photo or screenshot of the actual code."));
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("Could not read that image.")); };
    img.src = url;
  });
}

export default function QRScanner({ onDecoded, onError }) {
  const ref = useRef(); const [busy, setBusy] = useState(false); const [preview, setPreview] = useState(null);
  const handle = async (file) => {
    if (!file) return;
    if (!file.type.startsWith("image/") || file.size > 8 * 1024 * 1024) return onError("Please choose an image under 8 MB.");
    setBusy(true); setPreview(URL.createObjectURL(file));
    try { onDecoded(await decodeImage(file)); } catch (e) { onError(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="space-y-3">
      <div onClick={() => ref.current.click()} onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); handle(e.dataTransfer.files[0]); }}
        className="border-2 border-dashed border-slate-300 rounded-xl p-8 text-center cursor-pointer hover:bg-slate-50">
        <Upload className="mx-auto text-slate-400" /><p className="text-sm text-slate-600 mt-2">{busy ? "Decoding…" : "Click or drop a QR code image"}</p>
        <p className="text-xs text-slate-400">Decoded on your device — the link is never opened.</p>
        <input ref={ref} type="file" accept="image/*" hidden onChange={(e) => handle(e.target.files[0])} />
      </div>
      {preview && <img src={preview} alt="Uploaded QR" className="max-h-40 mx-auto rounded border" />}
    </div>
  );
}

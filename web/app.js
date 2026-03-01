const imageInput = document.getElementById("imageInput");
const detectBtn = document.getElementById("detectBtn");
const statusEl = document.getElementById("status");
const countEl = document.getElementById("count");
const categoryEl = document.getElementById("category");
const boxesEl = document.getElementById("boxes");
const originImage = document.getElementById("originImage");
const markedImage = document.getElementById("markedImage");
const boxCanvas = document.getElementById("boxCanvas");

const apiBase = "http://127.0.0.1:5000";

let selectedFile = null;
let lastBoxes = [];

function setStatus(text, isError = false) {
  statusEl.textContent = text;
  statusEl.style.color = isError ? "#b2421c" : "#2f8f5b";
}

function safeJsonParse(text) {
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

function getRenderedImageRect(imgEl) {
  const cw = imgEl.clientWidth;
  const ch = imgEl.clientHeight;
  const nw = imgEl.naturalWidth || 1;
  const nh = imgEl.naturalHeight || 1;
  const cRatio = cw / ch;
  const nRatio = nw / nh;

  let rw = cw;
  let rh = ch;
  let ox = 0;
  let oy = 0;

  if (nRatio > cRatio) {
    rw = cw;
    rh = cw / nRatio;
    oy = (ch - rh) / 2;
  } else {
    rh = ch;
    rw = ch * nRatio;
    ox = (cw - rw) / 2;
  }

  return { rw, rh, ox, oy, nw, nh };
}

function drawBoxesOnCanvas(boxes) {
  const ctx = boxCanvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const w = boxCanvas.clientWidth;
  const h = boxCanvas.clientHeight;

  boxCanvas.width = Math.floor(w * dpr);
  boxCanvas.height = Math.floor(h * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);

  if (!boxes || boxes.length === 0 || !markedImage.naturalWidth) return;

  const { rw, rh, ox, oy, nw, nh } = getRenderedImageRect(markedImage);
  const sx = rw / nw;
  const sy = rh / nh;

  for (const b of boxes) {
    const x = ox + b.x * sx;
    const y = oy + b.y * sy;
    const bw = b.width * sx;
    const bh = b.height * sy;

    ctx.fillStyle = "rgba(255, 58, 58, 0.18)";
    ctx.fillRect(x, y, bw, bh);

    ctx.lineWidth = 3;
    ctx.strokeStyle = "#ff1f1f";
    ctx.strokeRect(x, y, bw, bh);

    const tag = `#${b.id}`;
    ctx.font = "bold 13px Segoe UI";
    const tw = ctx.measureText(tag).width + 12;
    const th = 20;
    const ty = Math.max(oy, y - th - 2);

    ctx.fillStyle = "#ff1f1f";
    ctx.fillRect(x, ty, tw, th);
    ctx.fillStyle = "#ffffff";
    ctx.fillText(tag, x + 6, ty + 14);
  }
}

function renderBoxes(boxes) {
  boxesEl.innerHTML = "";
  if (!boxes || boxes.length === 0) {
    const li = document.createElement("li");
    li.textContent = "未检测到可标注区域";
    boxesEl.appendChild(li);
    return;
  }

  for (const box of boxes) {
    const li = document.createElement("li");
    li.textContent = `#${box.id} x:${box.x}, y:${box.y}, w:${box.width}, h:${box.height}, area:${box.area}`;
    boxesEl.appendChild(li);
  }
}

setStatus("前端固定连接识别服务: http://127.0.0.1:5000", false);

imageInput.addEventListener("change", () => {
  const [file] = imageInput.files || [];
  selectedFile = file || null;

  if (!selectedFile) {
    detectBtn.disabled = true;
    setStatus("等待上传图片");
    return;
  }

  const reader = new FileReader();
  reader.onload = (event) => {
    originImage.src = event.target && event.target.result ? event.target.result : "";
    markedImage.removeAttribute("src");
    lastBoxes = [];
    drawBoxesOnCanvas([]);
    countEl.textContent = "-";
    categoryEl.textContent = "-";
    boxesEl.innerHTML = "";
    setStatus("图片已加载，点击开始识别");
    detectBtn.disabled = false;
  };
  reader.readAsDataURL(selectedFile);
});

markedImage.addEventListener("load", () => drawBoxesOnCanvas(lastBoxes));
window.addEventListener("resize", () => drawBoxesOnCanvas(lastBoxes));

detectBtn.addEventListener("click", async () => {
  if (!selectedFile) return;

  detectBtn.disabled = true;
  setStatus("识别中，请稍候...");

  try {
    const formData = new FormData();
    formData.append("image", selectedFile);

    const response = await fetch(`${apiBase}/api/detect`, {
      method: "POST",
      body: formData,
    });

    const raw = await response.text();
    const data = safeJsonParse(raw);

    if (!response.ok) {
      if (response.status === 405) {
        throw new Error("请求失败(405)：请运行 python src/web_app.py，并从 http://127.0.0.1:5000 打开页面");
      }
      const message = data && data.error ? data.error : `请求失败(${response.status})`;
      throw new Error(message);
    }

    if (!data || !data.markedImage) {
      throw new Error("接口返回格式异常：缺少 markedImage");
    }

    lastBoxes = data.boxes || [];
    markedImage.src = data.markedImage;
    countEl.textContent = String(data.count ?? "-");
    categoryEl.textContent = data.category || "unknown";
    renderBoxes(lastBoxes);
    setStatus(`识别完成，共检测到 ${data.count} 个区域`);
  } catch (error) {
    const msg = error && error.message ? error.message : "识别失败";
    if (String(msg).toLowerCase().includes("failed to fetch")) {
      setStatus("网络请求失败：请确认 python src/web_app.py 已启动，且 127.0.0.1:5000 可访问", true);
    } else {
      setStatus(msg, true);
    }
  } finally {
    detectBtn.disabled = false;
  }
});

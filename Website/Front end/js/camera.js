let video;
let embeddings = [];
let currentInstruction = 0;
let sampleCount = 0;

const INSTRUCTIONS = [
  "Look straight at the camera",
  "Turn face LEFT", "Turn face RIGHT",
  "Look UP", "Look DOWN"
];

async function startCamera() {
  video = document.createElement("video");
  video.autoplay = true;

  const stream = await navigator.mediaDevices.getUserMedia({ video: true });
  video.srcObject = stream;

  document.querySelector(".camera-view").appendChild(video);
}

async function capture(studentId) {
  const canvas = document.createElement("canvas");
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;

  canvas.getContext("2d").drawImage(video, 0, 0);

  const image = canvas.toDataURL("image/jpeg");

  const res = await fetch("/api/extract_embedding", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ student_id: studentId, image })
  });

  const data = await res.json();

  if (data.success) {
    embeddings.push(data.embedding);
  }
}
const source = document.querySelector("#source");
const userPose = document.querySelector("#user-pose");
const buddy = document.querySelector("#buddy");
const buddyPose = document.querySelector("#buddy-pose");
const score = document.querySelector("#score");
const line = document.querySelector("#line");

function sourceText(state) {
  if (state.source === "rtsp") {
    return "已接上门口摄像头 " + (state.camera_label || "");
  }
  if (state.source === "starting") {
    return "正在连接画面…";
  }
  const reason = state.camera_error || "这台机器到不了办公室局域网";
  return reason + "。下面用一段真人举手的示例，跑的是同一套姿势识别。";
}

async function refresh() {
  try {
    const response = await fetch("/api/state", { cache: "no-store" });
    const state = await response.json();
    source.textContent = sourceText(state);
    userPose.textContent = state.user_pose_name || "—";
    buddy.textContent = state.character_name || "还没有";
    buddyPose.textContent = state.character_pose || "—";
    score.textContent = String(state.score ?? 0);
    line.textContent = state.line || "";
  } catch (error) {
    source.textContent = "页面还在等画面。";
  }
}

refresh();
setInterval(refresh, 400);

// Click-to-play YouTube: the player (and YouTube's cookies) load only after the visitor presses play.
// Without JS the preview is a plain link to the video on YouTube.
export function initVideos() {
  document.querySelectorAll("[data-yt]").forEach((box) => {
    const link = box.querySelector(".yt-link");
    if (!link) return;
    link.addEventListener("click", (event) => {
      event.preventDefault();
      const frame = document.createElement("iframe");
      frame.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(box.dataset.yt)}?autoplay=1&rel=0`;
      frame.title = box.dataset.title || "YouTube video";
      frame.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
      frame.allowFullscreen = true;
      frame.loading = "lazy";
      box.replaceChildren(frame);
      box.classList.add("is-playing");
    });
  });
}

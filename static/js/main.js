(() => {
    "use strict";

    const root = document.documentElement;
    const savedTheme = localStorage.getItem("twevo-theme");
    const preferredTheme = savedTheme || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    root.setAttribute("data-theme", preferredTheme);

    const syncThemeIcons = (theme) => {
        document.querySelectorAll(".theme-toggle i").forEach((icon) => {
            icon.className = theme === "dark" ? "bi bi-sun" : "bi bi-moon-stars";
        });
    };

    syncThemeIcons(preferredTheme);

    document.querySelectorAll(".theme-toggle").forEach((button) => {
        button.addEventListener("click", () => {
            const nextTheme = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
            root.setAttribute("data-theme", nextTheme);
            localStorage.setItem("twevo-theme", nextTheme);
            syncThemeIcons(nextTheme);
        });
    });

    document.querySelectorAll(".message-toast").forEach((toastElement) => {
        if (window.bootstrap && window.bootstrap.Toast) {
            bootstrap.Toast.getOrCreateInstance(toastElement).show();
        }
    });

    const csrfCookieName = "csrftoken";
    const getCookieSafe = (name) => {
        const match = document.cookie.split("; ").find((row) => row.startsWith(name + "="));
        return match ? decodeURIComponent(match.split("=").slice(1).join("=")) : "";
    };

    document.querySelectorAll(".like-button").forEach((button) => {
        button.addEventListener("click", async () => {
            const response = await fetch(button.dataset.url, {
                method: "POST",
                headers: {
                    "X-CSRFToken": getCookieSafe(csrfCookieName),
                    "X-Requested-With": "XMLHttpRequest",
                },
            });
            if (!response.ok) return;
            const data = await response.json();
            button.queryList = null;
            button.classList.toggle("liked", data.liked);
            button.querySelector(".like-count").textContent = data.like_count;
            const icon = button.querySelector("i");
            icon.className = data.liked ? "bi bi-heart-fill" : "bi bi-heart";
        });
    });

    document.querySelectorAll(".follow-button").forEach((button) => {
        button.addEventListener("click", async () => {
            const response = await fetch(button.dataset.url, {
                method: "POST",
                headers: {
                    "X-CSRFToken": getCookieSafe(csrfCookieName),
                    "X-Requested-With": "XMLHttpRequest",
                },
            });
            if (!response.ok) return;
            const data = await response.json();
            button.dataset.following = data.following ? "true" : "false";
            button.textContent = data.following ? "Following" : "Follow";
            button.classList.toggle("btn-primary", !data.following);
            button.classList.toggle("btn-outline-primary", data.following);
        });
    });

    const textarea = document.getElementById("tweet-text");
    const counter = document.getElementById("character-counter");
    if (textarea) {
        textarea.classList.add("compose-textarea");
        const grow = () => {
            textarea.style.height = "auto";
            textarea.style.height = `${textarea.scrollHeight}px`;
            if (!counter) return;
            const length = textarea.value.length;
            counter.textContent = `${length} / 280`;
            counter.classList.toggle("warning", length >= 240 && length < 280);
            counter.classList.toggle("error", length >= 280);
        };
        textarea.addEventListener("input", grow);
        grow();
    }

    document.querySelectorAll(".share-button").forEach((button) => {
        button.addEventListener("click", async () => {
            const url = new URL(button.dataset.shareUrl, window.location.origin);
            try {
                await navigator.clipboard.writeText(url.toString());
                const label = button.querySelector("span");
                if (label) {
                    label.textContent = "Copied";
                    setTimeout(() => { label.textContent = "Share"; }, 1600);
                }
            } catch (_) {
                window.location.href = url.toString();
            }
        });
    });

    const trendingContainer = document.getElementById("trending-hashtags");
    if (trendingContainer) {
        const counts = new Map();
        document.querySelectorAll(".tweet-text").forEach((text) => {
            const matches = text.textContent.match(/#[A-Za-z0-9_]+/g) || [];
            matches.forEach((tag) => counts.set(tag, (counts.get(tag) || 0) + 1));
        });
        const trending = [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 5);
        if (trending.length) {
            trendingContainer.innerHTML = "";
            trending.forEach(([tag, count]) => {
                const link = document.createElement("a");
                link.href = `${window.location.pathname}?q=${encodeURIComponent(tag)}`;
                link.innerHTML = `<strong>${tag}</strong><span class="text-muted">${count} posts</span>`;
                trendingContainer.appendChild(link);
            });
        }
    }
})();

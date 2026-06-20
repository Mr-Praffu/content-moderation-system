const API = "http://127.0.0.1:8000";

const qs = (selector) => document.querySelector(selector);

const getToken = () => localStorage.getItem("token");
const setToken = (token) => localStorage.setItem("token", token);
const clearToken = () => localStorage.removeItem("token");

const authDiv = qs("#auth");
const appDiv = qs("#app");

const loginForm = qs("#loginForm");
const signupForm = qs("#signupForm");
const otpForm = qs("#otpForm");
const postForm = qs("#postForm");

const authTabs = qs("#authTabs");
const loginTab = qs("#loginTab");
const signupTab = qs("#signupTab");
const toggleLink = qs("#toggleLink");
const toggleLinkSignup = qs("#toggleLinkSignup");
const otpBackBtn = qs("#otpBackBtn");
const logoutBtn = qs("#logoutBtn");
const clearBtn = qs("#clearBtn");

const postText = qs("#postText");
const postImage = qs("#postImage");
const imagePreview = qs("#imagePreview");
const previewCard = qs("#previewCard");
const charCount = qs("#charCount");
const contentHint = qs("#contentHint");
const composerStatus = qs("#composerStatus");
const aiBar = qs("#aiBar");
const toxicMeter = qs("#toxMeter");
const searchInput = qs("#searchInput");
const feedFilter = qs("#feedFilter");
const feed = qs("#feed");
const emptyState = qs("#emptyState");
const welcomeUser = qs("#welcomeUser");
const profileAvatar = qs("#profileAvatar");
const totalPostsStat = qs("#totalPostsStat");
const imagePostsStat = qs("#imagePostsStat");
const textPostsStat = qs("#textPostsStat");

let pendingSignup = null;
let currentUsername = "User";
let allPosts = [];

function showToast(message, type = "success") {
  const toast = qs("#toast");
  toast.textContent = message;
  toast.className = "show";
  if (type === "error") toast.classList.add("error");
  if (type === "warn") toast.classList.add("warn");
  setTimeout(() => {
    toast.classList.remove("show", "error", "warn");
  }, 2800);
}

function showForm(formId) {
  [loginForm, signupForm, otpForm].forEach((form) => form.classList.add("hidden"));
  document.getElementById(formId).classList.remove("hidden");

  const isOtpStep = formId === "otpForm";
  authTabs.classList.toggle("hidden", isOtpStep);
  loginTab.classList.toggle("active", formId === "loginForm");
  signupTab.classList.toggle("active", formId === "signupForm");

  if (isOtpStep) {
    setTimeout(() => qs("#otpCode").focus(), 0);
  }
}

function setCurrentUser(name) {
  currentUsername = name || "User";
  welcomeUser.textContent = currentUsername;
  profileAvatar.textContent = currentUsername.charAt(0).toUpperCase();
}

function showAuth() {
  authDiv.classList.remove("hidden");
  appDiv.classList.add("hidden");
  showForm("loginForm");
}

function showApp() {
  authDiv.classList.add("hidden");
  appDiv.classList.remove("hidden");
  setCurrentUser(localStorage.getItem("username") || currentUsername);
  loadFeed();
}

function startPostLoading() {
  qs("#postBtn").classList.add("loading");
  qs("#postTextBtn").classList.add("hidden");
  qs("#loader").classList.remove("hidden");
  composerStatus.textContent = "Moderation in progress";
  toxicMeter.textContent = "Analysing text and image content...";
  toxicMeter.className = "tox-meter";
  aiBar.style.opacity = "1";
  aiBar.style.width = "10%";
}

function stopPostLoading() {
  qs("#postBtn").classList.remove("loading");
  qs("#postTextBtn").classList.remove("hidden");
  qs("#loader").classList.add("hidden");
}

function resetComposer() {
  postText.value = "";
  postImage.value = "";
  imagePreview.src = "";
  imagePreview.classList.add("hidden");
  previewCard.classList.remove("has-image");
  previewCard.querySelector(".preview-empty").classList.remove("hidden");
  toxicMeter.textContent = "Awaiting content submission";
  toxicMeter.className = "tox-meter";
  composerStatus.textContent = "Ready to analyse";
  aiBar.style.width = "0%";
  aiBar.style.opacity = "0";
  updateComposerMeta();
}

function updateComposerMeta() {
  const textLength = postText.value.trim().length;
  const hasImage = !!postImage.files[0];
  charCount.textContent = `${textLength} character${textLength === 1 ? "" : "s"}`;

  if (textLength === 0 && !hasImage) {
    contentHint.textContent = "Add text, image, or both";
  } else if (textLength > 0 && hasImage) {
    contentHint.textContent = "Text + image post ready";
  } else if (hasImage) {
    contentHint.textContent = "Image-only post ready";
  } else {
    contentHint.textContent = "Text-only post ready";
  }
}

function updateStats(posts) {
  totalPostsStat.textContent = posts.length;
  imagePostsStat.textContent = posts.filter((post) => post.image_path).length;
  textPostsStat.textContent = posts.filter((post) => post.text && !post.image_path).length;
}

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderFeed() {
  const term = searchInput.value.trim().toLowerCase();
  const filter = feedFilter.value;

  const visiblePosts = allPosts.filter((post) => {
    const author = post.author?.username?.toLowerCase() || "";
    const text = post.text?.toLowerCase() || "";
    const matchesSearch = !term || author.includes(term) || text.includes(term);
    const matchesFilter =
      filter === "all" ||
      (filter === "image" && !!post.image_path) ||
      (filter === "text" && !post.image_path);

    return matchesSearch && matchesFilter;
  });

  feed.innerHTML = "";
  emptyState.classList.toggle("hidden", visiblePosts.length !== 0);

  visiblePosts.forEach((post) => {
    const card = document.createElement("article");
    card.className = "feed-item";

    const safeText = post.text ? escapeHtml(post.text) : "";
    const username = escapeHtml(post.author?.username || "Unknown");
    const createdAt = new Date(post.created_at + "Z").toLocaleString();

    card.innerHTML = `
      <div class="feed-item-head">
        <div class="feed-avatar">${username.charAt(0).toUpperCase()}</div>
        <div>
          <h4>${username}</h4>
          <span>${createdAt}</span>
        </div>
      </div>
      ${safeText ? `<p class="post-text">${safeText}</p>` : ""}
      ${post.image_path ? `
        <div class="img-wrap">
          <img src="${API}/${post.image_path}" class="feed-img" alt="User uploaded post image">
        </div>
      ` : ""}
      <div class="post-footer">
        <span class="content-tag">${post.image_path ? "Image post" : "Text post"}</span>
        <button class="del" data-id="${post.id}" type="button">Delete</button>
      </div>
    `;

    feed.appendChild(card);
  });

  document.querySelectorAll(".del").forEach((button) => {
    button.onclick = async () => {
      const postId = button.dataset.id;
      const response = await fetch(`${API}/posts/${postId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${getToken()}` }
      });

      if (!response.ok) {
        showToast("Delete failed", "error");
        return;
      }

      showToast("Post deleted");
      loadFeed();
    };
  });
}

async function loadFeed() {
  try {
    const response = await fetch(`${API}/posts/`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    });

    if (!response.ok) {
      throw new Error("Feed request failed");
    }

    allPosts = await response.json();
    updateStats(allPosts);
    renderFeed();
  } catch (error) {
    showToast("Could not load feed", "error");
  }
}

loginTab.onclick = () => showForm("loginForm");
signupTab.onclick = () => showForm("signupForm");
toggleLink.onclick = () => showForm("signupForm");
toggleLinkSignup.onclick = () => showForm("loginForm");
otpBackBtn.onclick = () => showForm("signupForm");
postText.addEventListener("input", updateComposerMeta);
searchInput.addEventListener("input", renderFeed);
feedFilter.addEventListener("change", renderFeed);

postImage.addEventListener("change", () => {
  updateComposerMeta();

  const file = postImage.files[0];
  if (!file) {
    imagePreview.src = "";
    imagePreview.classList.add("hidden");
    previewCard.classList.remove("has-image");
    previewCard.querySelector(".preview-empty").classList.remove("hidden");
    return;
  }

  const reader = new FileReader();
  reader.onload = () => {
    imagePreview.src = reader.result;
    imagePreview.classList.remove("hidden");
    previewCard.classList.add("has-image");
    previewCard.querySelector(".preview-empty").classList.add("hidden");
  };
  reader.readAsDataURL(file);
});

clearBtn.onclick = () => resetComposer();

loginForm.onsubmit = async (event) => {
  event.preventDefault();

  try {
    const response = await fetch(`${API}/login/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: qs("#loginUser").value.trim(),
        password: qs("#loginPass").value
      })
    });

    const data = await response.json();
    if (!response.ok) {
      showToast(data.detail || "Login failed", "error");
      return;
    }

    setToken(data.access_token);
    localStorage.setItem("username", qs("#loginUser").value.trim());
    setCurrentUser(qs("#loginUser").value.trim());
    showToast("Login successful");
    showApp();
  } catch (error) {
    showToast("Server not responding", "error");
  }
};

signupForm.onsubmit = async (event) => {
  event.preventDefault();

  pendingSignup = {
    username: qs("#signUser").value.trim(),
    email: qs("#signEmail").value.trim(),
    password: qs("#signPass").value
  };

  try {
    const response = await fetch(`${API}/signup/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(pendingSignup)
    });

    const data = await response.json();
    if (!response.ok) {
      showToast(data.detail || "Signup failed", "error");
      return;
    }

    showForm("otpForm");

    if (data.demo_otp) {
      qs("#otpCode").value = data.demo_otp;
      showToast(`Email failed. Demo OTP: ${data.demo_otp}`, "warn");
      return;
    }

    showToast("OTP sent to email");
  } catch (error) {
    showToast("Server not responding", "error");
  }
};

otpForm.onsubmit = async (event) => {
  event.preventDefault();

  if (!pendingSignup) {
    showToast("Please complete signup first", "warn");
    showForm("signupForm");
    return;
  }

  try {
    const otp = qs("#otpCode").value.trim();
    const response = await fetch(`${API}/verify-otp/?otp=${encodeURIComponent(otp)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(pendingSignup)
    });

    const data = await response.json();
    if (!response.ok) {
      showToast(data.detail || "OTP invalid", "error");
      return;
    }

    showToast("Account verified");
    qs("#otpCode").value = "";
    showForm("loginForm");
  } catch (error) {
    showToast("Server not responding", "error");
  }
};

postForm.onsubmit = async (event) => {
  event.preventDefault();

  if (!getToken()) {
    showToast("Please log in first", "warn");
    showAuth();
    return;
  }

  const form = new FormData();
  const textValue = postText.value.trim();
  const selectedImage = postImage.files[0];

  if (textValue) form.append("text", textValue);
  if (selectedImage) form.append("image", selectedImage);

  startPostLoading();

  let progress = 10;
  const progressTimer = setInterval(() => {
    progress += Math.random() * 12;
    if (progress < 92) {
      aiBar.style.width = `${progress}%`;
    }
  }, 260);

  try {
    const response = await fetch(`${API}/posts/`, {
      method: "POST",
      headers: { Authorization: `Bearer ${getToken()}` },
      body: form
    });

    const data = await response.json();
    clearInterval(progressTimer);
    aiBar.style.width = "100%";
    stopPostLoading();

    if (!response.ok) {
      composerStatus.textContent = "Blocked by moderation";
      toxicMeter.textContent = data.detail || "Content blocked";
      toxicMeter.className = "tox-meter error";
      showToast(data.detail || "Toxic content blocked", "error");
      return;
    }

    composerStatus.textContent = "Approved and published";
    toxicMeter.textContent = "Content passed moderation checks";
    toxicMeter.className = "tox-meter success";
    showToast("Post uploaded");
    resetComposer();
    loadFeed();
  } catch (error) {
    clearInterval(progressTimer);
    stopPostLoading();
    composerStatus.textContent = "Network issue";
    toxicMeter.textContent = "Server not responding";
    toxicMeter.className = "tox-meter error";
    showToast("Server not responding", "error");
  }
};

logoutBtn.onclick = () => {
  clearToken();
  localStorage.removeItem("username");
  showToast("Logged out");
  showAuth();
};

updateComposerMeta();
getToken() ? showApp() : showAuth();

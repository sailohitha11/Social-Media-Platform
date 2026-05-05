// ── Char Counter ──────────────────────────────────────────────────
const textarea = document.getElementById('post-content-input');
const charCount = document.getElementById('char-count');
if (textarea && charCount) {
  textarea.addEventListener('input', () => {
    const len = textarea.value.length;
    const max = 2200;
    charCount.textContent = max - len;
    charCount.className = 'char-count';
    if (len > max * 0.85) charCount.classList.add('warn');
    if (len > max * 0.95) charCount.classList.add('danger');
  });
}

// ── Image Preview in Composer ─────────────────────────────────────
const imageInput = document.getElementById('post-image-input');
const imagePreview = document.getElementById('image-preview');
const imagePreviewWrap = document.getElementById('image-preview-wrap');
if (imageInput && imagePreview) {
  imageInput.addEventListener('change', () => {
    const file = imageInput.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (e) => {
        imagePreview.src = e.target.result;
        imagePreviewWrap.style.display = 'block';
      };
      reader.readAsDataURL(file);
    }
  });
}
const removeImgBtn = document.getElementById('remove-image-btn');
if (removeImgBtn) {
  removeImgBtn.addEventListener('click', () => {
    imageInput.value = '';
    imagePreviewWrap.style.display = 'none';
    imagePreview.src = '';
  });
}

// ── Async Like Toggle ─────────────────────────────────────────────
document.addEventListener('click', async (e) => {
  const btn = e.target.closest('.like-btn');
  if (!btn) return;
  e.preventDefault();
  const postId = btn.dataset.postId;
  const csrfToken = getCookie('csrftoken');
  try {
    btn.classList.add('like-anim');
    setTimeout(() => btn.classList.remove('like-anim'), 300);
    const res = await fetch(`/post/${postId}/like/`, {
      method: 'POST',
      headers: { 'X-CSRFToken': csrfToken, 'Content-Type': 'application/json' },
    });
    if (res.ok) {
      const data = await res.json();
      const countEl = btn.querySelector('.count');
      if (countEl) countEl.textContent = data.count;
      btn.classList.toggle('liked', data.liked);
      const icon = btn.querySelector('.like-icon');
      if (icon) icon.textContent = data.liked ? '❤️' : '🤍';
    }
  } catch (err) {
    console.error('Like failed:', err);
  }
});

// ── Async Comment Submit ──────────────────────────────────────────
document.addEventListener('submit', async (e) => {
  const form = e.target.closest('.async-comment-form');
  if (!form) return;
  e.preventDefault();
  const postId = form.dataset.postId;
  const input = form.querySelector('.comment-input');
  const content = input.value.trim();
  if (!content) return;
  const csrfToken = getCookie('csrftoken');
  try {
    const res = await fetch(`/post/${postId}/comment/`, {
      method: 'POST',
      headers: { 'X-CSRFToken': csrfToken, 'Content-Type': 'application/x-www-form-urlencoded' },
      body: `content=${encodeURIComponent(content)}`,
    });
    if (res.ok) {
      const data = await res.json();
      if (data.success) {
        const list = document.getElementById(`comments-list-${postId}`);
        if (list) {
          const div = document.createElement('div');
          div.className = 'comment-item';
          div.innerHTML = `
            <img src="${data.avatar_url}" class="avatar avatar-xs" alt="${data.username}" onerror="this.src='https://api.dicebear.com/7.x/identicon/svg?seed=${data.username}'">
            <div class="comment-body">
              <div class="comment-author">${data.username}</div>
              <div class="comment-text">${escapeHtml(data.content)}</div>
            </div>`;
          list.appendChild(div);
        }
        const countEl = form.closest('.post-card, .post-detail')?.querySelector(`.comment-count-${postId}`);
        if (countEl) countEl.textContent = data.count;
        input.value = '';
      }
    }
  } catch (err) {
    console.error('Comment failed:', err);
  }
});

// ── Async Follow Toggle ───────────────────────────────────────────
document.addEventListener('click', async (e) => {
  const btn = e.target.closest('.btn-follow');
  if (!btn) return;
  
  const username = btn.dataset.username;
  const csrfToken = getCookie('csrftoken');
  try {
    const res = await fetch(`/profile/${username}/follow/`, {
      method: 'POST',
      headers: { 'X-CSRFToken': csrfToken },
    });
    if (res.ok) {
      const data = await res.json();
      const isFollowing = data.following;
      
      // Update ALL buttons for this user (if multiple exist on page)
      document.querySelectorAll(`.btn-follow[data-username="${username}"]`).forEach(b => {
        b.textContent = isFollowing ? 'Following' : 'Follow';
        b.classList.toggle('following', isFollowing);
      });
      
      // Update follower count if we are on that user's profile
      const followerCountEl = document.getElementById('follower-count');
      if (followerCountEl && btn.closest('.profile-header')) {
         followerCountEl.textContent = data.followers_count;
      }
    }
  } catch (err) {
    console.error('Follow failed:', err);
  }
});

// ── Dropdown Menus ────────────────────────────────────────────────
document.addEventListener('click', (e) => {
  const trigger = e.target.closest('.menu-trigger');
  if (trigger) {
    e.stopPropagation();
    const menu = trigger.nextElementSibling;
    document.querySelectorAll('.dropdown-menu.open').forEach(m => { if (m !== menu) m.classList.remove('open'); });
    menu.classList.toggle('open');
  } else {
    document.querySelectorAll('.dropdown-menu.open').forEach(m => m.classList.remove('open'));
  }
});

// ── Flash Message Auto-Dismiss ────────────────────────────────────
setTimeout(() => {
  document.querySelectorAll('.flash-msg').forEach(el => el.remove());
}, 4000);

// ── Helpers ───────────────────────────────────────────────────────
function getCookie(name) {
  const val = `; ${document.cookie}`;
  const parts = val.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
}
function escapeHtml(text) {
  const d = document.createElement('div');
  d.appendChild(document.createTextNode(text));
  return d.innerHTML;
}

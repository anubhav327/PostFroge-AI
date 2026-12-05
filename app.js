const API_BASE = "https://postfrogeai.onrender.com";

// 1. CREATE: Send JSON topic to POST /generate
document.getElementById("genForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const topicEl = document.getElementById("topic");
  const topic = topicEl.value.trim();
  if (!topic) return;

  const btn = document.getElementById("genBtn");
  const badge = document.getElementById("statusBadge");
  btn.disabled = true;
  btn.textContent = "Agent Running (15s)...";
  badge.className = "badge warn";
  badge.textContent = "Researching & Reviewing...";

  try {
    const res = await fetch(`${API_BASE}/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic })
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail ? JSON.stringify(data.detail) : "Generation failed");
    }

    badge.className = "badge ok";
    badge.textContent = "Saved to PostgreSQL!";
    topicEl.value = "";
    await loadPosts();
  } catch (err) {
    badge.className = "badge";
    badge.textContent = "Error: " + err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = "Generate & Save to PostgreSQL";
  }
});

// 2. READ: Fetch all saved posts from GET /posts
async function loadPosts() {
  const list = document.getElementById("postsList");
  try {
    const res = await fetch(`${API_BASE}/posts`);
    const posts = await res.json();

    if (!posts.length) {
      list.innerHTML = `<p style="color: var(--muted); font-size: 0.9rem;">No posts saved yet. Generate your first post above!</p>`;
      return;
    }

    list.innerHTML = posts.map(p => {
      const isApproved = p.approved ?? p.Approved ?? false;
      return `
        <div class="saved-card">
          <div class="card-top">
            <strong style="font-size: 0.95rem;">#${p.id} — ${p.topic}</strong>
            <span class="badge ${isApproved ? 'ok' : 'warn'}">${isApproved ? 'APPROVED' : 'DRAFT'} (Attempt ${p.attempt || 1})</span>
          </div>
          <textarea id="draft-${p.id}">${p.draft}</textarea>
          <div class="row">
            <button type="button" class="btn btn-save" onclick="updatePost(${p.id})">Save Edit (PUT)</button>
            <button type="button" class="btn btn-ghost" onclick="copyDraft(${p.id}, this)">Copy</button>
            <button type="button" class="btn btn-del" onclick="deletePost(${p.id})">Delete</button>
          </div>
        </div>
      `;
    }).join("");
  } catch (err) {
    list.innerHTML = `<p style="color: var(--danger); font-size: 0.9rem;">Could not load posts from FastAPI.</p>`;
  }
}

// 3. UPDATE: Edit post draft via PUT /posts/{id}
async function updatePost(id) {
  const updatedDraft = document.getElementById(`draft-${id}`).value;
  const res = await fetch(`${API_BASE}/posts/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ draft: updatedDraft })
  });
  if (res.ok) alert(`Post #${id} updated in PostgreSQL!`);
}

// 4. DELETE: Remove post via DELETE /posts/{id}
async function deletePost(id) {
  if (!confirm(`Delete Post #${id} permanently from PostgreSQL?`)) return;
  const res = await fetch(`${API_BASE}/posts/${id}`, { method: "DELETE" });
  if (res.ok) loadPosts();
}

function copyDraft(id, btn) {
  navigator.clipboard.writeText(document.getElementById(`draft-${id}`).value);
  btn.textContent = "Copied!";
  setTimeout(() => (btn.textContent = "Copy"), 1500);
}

document.getElementById("refreshBtn").addEventListener("click", loadPosts);
loadPosts();

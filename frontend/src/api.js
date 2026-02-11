import axios from "axios";

export const API_BASE = import.meta.env.VITE_API_BASE || "/api";

export const api = axios.create({
  baseURL: API_BASE,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export async function login(email, password) {
  const body = new URLSearchParams();
  body.append("username", email);
  body.append("password", password);

  const res = await api.post("/auth/jwt/login", body, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  return res.data;
}

export async function register(email, password) {
  const res = await api.post("/auth/register", { email, password });
  return res.data;
}

export async function me() {
  const res = await api.get("/users/me");
  return res.data;
}


export async function listAllPosts(limit = 20, offset = 0) {
  const res = await api.get(`/posts?limit=${limit}&offset=${offset}`);
  return res.data;
}

export async function listMyPosts(limit = 20, offset = 0) {
  const res = await api.get(`/posts/me?limit=${limit}&offset=${offset}`);
  return res.data;
}

export async function createPost({ text, file, originalPostId }) {
  const form = new FormData();
  form.append("text", text || "");
  if (file) form.append("file", file);
  if (originalPostId) form.append("original_post_id", String(originalPostId));

  const res = await api.post("/posts", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function deletePost(postId) {
  await api.delete(`/posts/${postId}`);
}


export async function searchUsers(q) {
  const res = await api.get(`/friends/users/search?q=${encodeURIComponent(q)}`);
  return res.data;
}

export async function sendFriendRequest(toUserId) {
  const res = await api.post(`/friends/requests/send?to_user_id=${encodeURIComponent(toUserId)}`);
  return res.data;
}

export async function listIncomingFriendRequests() {
  const res = await api.get(`/friends/requests/incoming`);
  return res.data;
}

export async function acceptFriendRequest(requestId) {
  const res = await api.post(`/friends/requests/${requestId}/accept`);
  return res.data;
}

export async function declineFriendRequest(requestId) {
  const res = await api.post(`/friends/requests/${requestId}/decline`);
  return res.data;
}

export async function listFriendsPosts(limit = 20, offset = 0) {
  const res = await api.get(`/posts/friends?limit=${limit}&offset=${offset}`);
  return res.data;
}


export async function listChats() {
  const res = await api.get(`/messages/chats`);
  return res.data;
}

export async function getOrCreateChatWith(otherUserId) {
  const res = await api.post(`/messages/chats/with/${otherUserId}`);
  return res.data;
}

export async function listChatMessages(chatId, limit = 50, offset = 0) {
  const res = await api.get(`/messages/chats/${chatId}/messages?limit=${limit}&offset=${offset}`);
  return res.data;
}

export async function sendChatMessage(chatId, text) {
  const res = await api.post(`/messages/chats/${chatId}/messages`, null, { params: { text } });
  return res.data;
}


export async function reportPost(postId, reason) {
  const res = await api.post(`/moderation/posts/${postId}/report`, null, {
    params: reason ? { reason } : undefined,
  });
  return res.data;
}
export async function listOpenPostReports(limit = 50, offset = 0) {
  const res = await api.get(`/moderation/reports/posts?limit=${limit}&offset=${offset}`);
  return res.data;
}

export async function resolvePostReport(reportId, action) {
  const res = await api.post(`/moderation/reports/posts/${reportId}/resolve`, null, { params: { action } });
  return res.data;
}

export async function adminListUsers() {
  const res = await api.get(`/admin/users`);
  return res.data;
}


export async function adminSetUserActive(userId, active) {
  const res = await api.patch(`/admin/users/${userId}/active`, null, { params: { active } });
  return res.data;
}


export async function likePost(postId) {
  const res = await api.post(`/posts/${postId}/like`);
  return res.data;
}

export async function unlikePost(postId) {
  const res = await api.delete(`/posts/${postId}/like`);
  return res.data;
}

export async function listPostComments(postId, limit = 50, offset = 0) {
  const res = await api.get(`/posts/${postId}/comments?limit=${limit}&offset=${offset}`);
  return res.data;
}

export async function addPostComment(postId, text) {
  const res = await api.post(`/posts/${postId}/comments`, null, { params: { text } });
  return res.data;
}

export async function deleteComment(commentId) {
  const res = await api.delete(`/posts/comments/${commentId}`);
  return res.data;
}


export async function getMyProfile() {
  const res = await api.get("/profile/me");
  return res.data;
}

export async function updateMyProfile(nickname) {
  const form = new FormData();
  form.append("nickname", nickname);
  const res = await api.patch("/profile/me", form);
  return res.data;
}

export async function uploadMyAvatar(file) {
  const form = new FormData();
  form.append("file", file);
  const res = await api.post("/profile/me/avatar", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function deleteMyAvatar() {
  const res = await api.delete("/profile/me/avatar");
  return res.data;
}

export async function updatePost(postId, { text, file, removeMedia }) {
  const form = new FormData();
  if (text !== undefined && text !== null) form.append("text", text);
  if (removeMedia) form.append("remove_media", "true");
  if (file) form.append("file", file);
  const res = await api.patch(`/posts/${postId}`, form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}


export async function listOutgoingFriendRequests() {
  const res = await api.get("/friends/requests/outgoing");
  return res.data;
}

export async function cancelFriendRequest(requestId) {
  const res = await api.delete(`/friends/requests/${requestId}`);
  return res.data;
}

export async function listFriends() {
  const res = await api.get("/friends/list");
  return res.data;
}

export async function removeFriend(userId) {
  const res = await api.delete(`/friends/${userId}`);
  return res.data;
}

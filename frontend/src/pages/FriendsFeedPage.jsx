import React, { useEffect, useState } from "react";
import { Card, Input, List, Button, Spin, message, Tag, Space, Modal, Upload, Divider, Avatar } from "antd";
import { UploadOutlined } from "@ant-design/icons";
import { useNavigate } from "react-router-dom";
import {
  acceptFriendRequest,
  declineFriendRequest,
  listIncomingFriendRequests,
  listOutgoingFriendRequests,
  cancelFriendRequest,
  listFriends,
  removeFriend,
  listFriendsPosts,
  searchUsers,
  sendFriendRequest,
  likePost,
  unlikePost,
  createPost,
  reportPost,
  getOrCreateChatWith,
  listPostComments,
  addPostComment,
} from "../api.js";

function OriginalBlock({ original }) {
  if (!original) return null;
  return (
    <div style={{ marginTop: 10, padding: 12, border: "1px solid rgba(0,0,0,0.08)", borderRadius: 8 }}>
      <div style={{ fontSize: 12, opacity: 0.7 }}>Repost of post #{original.id}</div>
      <div style={{ marginTop: 6, whiteSpace: "pre-wrap" }}>{original.text}</div>
      {original.media_url && (
        <div style={{ marginTop: 10 }}>
          <img alt="media" src={original.media_url} style={{ maxWidth: "100%", borderRadius: 10 }} />
        </div>
      )}
    </div>
  );
}

function PostCard({ post, onReload }) {
  const [commentsOpen, setCommentsOpen] = useState(false);
  const [commentsLoading, setCommentsLoading] = useState(false);
  const [comments, setComments] = useState([]);
  const [commentText, setCommentText] = useState("");

  const [repostOpen, setRepostOpen] = useState(false);
  const [repostText, setRepostText] = useState("");
  const [repostFiles, setRepostFiles] = useState([]);

  const [reportOpen, setReportOpen] = useState(false);
  const [reportReason, setReportReason] = useState("");

  const loadComments = async () => {
    setCommentsLoading(true);
    try {
      const data = await listPostComments(post.id, 50, 0);
      setComments(data.items || []);
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось загрузить комментарии");
    } finally {
      setCommentsLoading(false);
    }
  };

  const onToggleComments = async () => {
    const next = !commentsOpen;
    setCommentsOpen(next);
    if (next) await loadComments();
  };

  const onAddComment = async () => {
    const t = commentText.trim();
    if (!t) return;
    try {
      await addPostComment(post.id, t);
      setCommentText("");
      await loadComments();
      await onReload();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось добавить комментарий");
    }
  };

  const onLikeToggle = async () => {
    try {
      if (post.liked_by_me) await unlikePost(post.id);
      else await likePost(post.id);
      await onReload();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось поставить лайк");
    }
  };

  const onRepost = async () => {
    const t = repostText.trim();
    if (!t) {
      message.error("Для репоста нужен комментарий");
      return;
    }
    try {
      const file = repostFiles.length ? repostFiles[0].originFileObj : null;
      await createPost({ text: t, file, originalPostId: post.id });
      message.success("Репост создан");
      setRepostOpen(false);
      setRepostText("");
      setRepostFiles([]);
      await onReload();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось сделать репост");
    }
  };

  const onReport = async () => {
    try {
      await reportPost(post.id, reportReason.trim() || undefined);
      message.success("Отправлено в модерацию");
      setReportOpen(false);
      setReportReason("");
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось отправить репорт");
    }
  };

  return (
    <Card style={{ marginBottom: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
        <div style={{ fontSize: 12, opacity: 0.7 }}>
          Post #{post.id} • {new Date(post.created_at).toLocaleString()}
          {post.original_post_id ? <Tag style={{ marginLeft: 8 }}>repost</Tag> : null}
        </div>
        <Space>
          <Button onClick={() => setRepostOpen(true)}>Repost</Button>
          <Button onClick={onToggleComments}>Comments ({post.comment_count || 0})</Button>
          <Button danger onClick={() => setReportOpen(true)}>Report</Button>
          <Button type={post.liked_by_me ? "primary" : "default"} onClick={onLikeToggle}>
            Like ({post.like_count || 0})
          </Button>
        </Space>
      </div>

      <div style={{ marginTop: 10, whiteSpace: "pre-wrap" }}>{post.text}</div>

      {post.media_url && (
        <div style={{ marginTop: 12 }}>
          <img alt="media" src={post.media_url} style={{ maxWidth: "100%", borderRadius: 12 }} />
        </div>
      )}

      <OriginalBlock original={post.original_post} />

      {commentsOpen && (
        <>
          <Divider />
          {commentsLoading ? (
            <Spin />
          ) : (
            <List
              size="small"
              dataSource={comments}
              locale={{ emptyText: "Комментариев нет" }}
              renderItem={(c) => (
                <List.Item>
                  <div style={{ width: "100%" }}>
                    <div style={{ fontSize: 12, opacity: 0.7 }}>
                      {new Date(c.created_at).toLocaleString()} • {String(c.author_id).slice(0, 8)}
                    </div>
                    <div style={{ whiteSpace: "pre-wrap" }}>{c.text}</div>
                  </div>
                </List.Item>
              )}
            />
          )}

          <Space.Compact style={{ width: "100%", marginTop: 10 }}>
            <Input
              value={commentText}
              onChange={(e) => setCommentText(e.target.value)}
              placeholder="Написать комментарий..."
              onPressEnter={onAddComment}
            />
            <Button type="primary" onClick={onAddComment}>
              Отправить
            </Button>
          </Space.Compact>
        </>
      )}

      <Modal
        title={`Repost post #${post.id}`}
        open={repostOpen}
        onCancel={() => setRepostOpen(false)}
        onOk={onRepost}
        okText="Репостнуть"
      >
        <Input.TextArea
          rows={4}
          value={repostText}
          onChange={(e) => setRepostText(e.target.value)}
          placeholder="Комментарий к репосту..."
        />
        <div style={{ marginTop: 12 }}>
          <Upload
            beforeUpload={() => false}
            fileList={repostFiles}
            onChange={({ fileList }) => setRepostFiles(fileList.slice(-1))}
            maxCount={1}
          >
            <Button icon={<UploadOutlined />}>Фото (опционально)</Button>
          </Upload>
        </div>
      </Modal>

      <Modal
        title={`Report post #${post.id}`}
        open={reportOpen}
        onCancel={() => setReportOpen(false)}
        onOk={onReport}
        okText="Отправить"
      >
        <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 8 }}>Причина необязательна.</div>
        <Input.TextArea
          rows={4}
          value={reportReason}
          onChange={(e) => setReportReason(e.target.value)}
          placeholder="Причина..."
        />
      </Modal>
    </Card>
  );
}

export default function FriendsFeedPage() {
  const nav = useNavigate();

  const [loading, setLoading] = useState(true);
  const [posts, setPosts] = useState([]);

  // friends search + request
  const [q, setQ] = useState("");
  const [searching, setSearching] = useState(false);
  const [results, setResults] = useState([]);

  // incoming requests
  const [reqLoading, setReqLoading] = useState(false);
  const [incoming, setIncoming] = useState([]);

  // outgoing requests
  const [outLoading, setOutLoading] = useState(false);
  const [outgoing, setOutgoing] = useState([]);

  // friends list
  const [friendsLoading, setFriendsLoading] = useState(false);
  const [friends, setFriends] = useState([]);

  const loadPosts = async () => {
    setLoading(true);
    try {
      const data = await listFriendsPosts(30, 0);
      setPosts(data.items || []);
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось загрузить посты друзей");
    } finally {
      setLoading(false);
    }
  };

  const loadIncoming = async () => {
    setReqLoading(true);
    try {
      const data = await listIncomingFriendRequests();
      setIncoming(data.items || []);
    } catch {
      // ignore
    } finally {
      setReqLoading(false);
    }
  };

  const loadOutgoing = async () => {
    setOutLoading(true);
    try {
      const data = await listOutgoingFriendRequests();
      setOutgoing(data.items || []);
    } catch {
      // ignore
    } finally {
      setOutLoading(false);
    }
  };

  const loadFriends = async () => {
    setFriendsLoading(true);
    try {
      const data = await listFriends();
      setFriends(data.items || []);
    } catch {
      // ignore
    } finally {
      setFriendsLoading(false);
    }
  };

  const loadAll = async () => {
    await Promise.all([loadPosts(), loadIncoming(), loadOutgoing(), loadFriends()]);
  };

  useEffect(() => {
    loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const onSearch = async () => {
    const qq = q.trim();
    if (qq.length < 2) {
      setResults([]);
      return;
    }
    setSearching(true);
    try {
      const data = await searchUsers(qq);
      setResults(data.items || []);
    } catch {
      message.error("Поиск не удался");
    } finally {
      setSearching(false);
    }
  };

  const onSendRequest = async (userId) => {
    try {
      await sendFriendRequest(userId);
      message.success("Запрос отправлен");
      await loadOutgoing();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось отправить запрос");
    }
  };

  const onAccept = async (requestId) => {
    try {
      await acceptFriendRequest(requestId);
      message.success("Принято");
      await loadAll();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось принять");
    }
  };

  const onDecline = async (requestId) => {
    try {
      await declineFriendRequest(requestId);
      message.success("Отклонено");
      await loadIncoming();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось отклонить");
    }
  };

  const onCancelOutgoing = async (requestId) => {
    try {
      await cancelFriendRequest(requestId);
      message.success("Отменено");
      await loadOutgoing();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось отменить");
    }
  };

  const onRemoveFriend = async (userId) => {
    try {
      await removeFriend(userId);
      message.success("Удалён из друзей");
      await loadAll();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось удалить");
    }
  };

  const onChat = async (userId) => {
    try {
      const data = await getOrCreateChatWith(userId);
      localStorage.setItem("open_chat_id", String(data.chat.id));
      nav("/app/messages");
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось открыть чат");
    }
  };

  return (
    <div style={{ padding: 24, maxWidth: 1050 }}>
      <h2>Друзья</h2>

      <Card style={{ marginBottom: 16 }} title="Мои друзья">
        {friendsLoading ? (
          <Spin />
        ) : (
          <List
            size="small"
            dataSource={friends}
            locale={{ emptyText: "Пока нет друзей" }}
            renderItem={(u) => (
              <List.Item
                actions={[
                  <Button key="chat" onClick={() => onChat(u.id)}>Chat</Button>,
                  <Button key="rm" danger onClick={() => onRemoveFriend(u.id)}>Remove</Button>,
                ]}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <Avatar src={u.avatar_url || undefined}>
                    {(u.nickname || u.email || "?").slice(0, 1).toUpperCase()}
                  </Avatar>
                  <div>
                    <div style={{ fontWeight: 600 }}>{u.nickname} <Tag>{u.email}</Tag></div>
                    <div style={{ fontSize: 12, opacity: 0.7 }}>id: {String(u.id).slice(0, 8)}</div>
                  </div>
                </div>
              </List.Item>
            )}
          />
        )}
      </Card>

      <Card style={{ marginBottom: 16 }} title="Найти пользователя и добавить в друзья">
        <Space.Compact style={{ width: "100%" }}>
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="ник или email" onPressEnter={onSearch} />
          <Button onClick={onSearch} loading={searching}>Поиск</Button>
        </Space.Compact>

        <div style={{ marginTop: 12 }}>
          <List
            size="small"
            dataSource={results}
            locale={{ emptyText: "Нет результатов" }}
            renderItem={(u) => (
              <List.Item
                actions={[
                  <Button key="add" type="primary" onClick={() => onSendRequest(u.id)}>Добавить</Button>,
                ]}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <Avatar src={u.avatar_url || undefined}>
                    {(u.nickname || u.email || "?").slice(0, 1).toUpperCase()}
                  </Avatar>
                  <div>
                    <div style={{ fontWeight: 600 }}>{u.nickname} <Tag>{u.email}</Tag></div>
                    <div style={{ fontSize: 12, opacity: 0.7 }}>id: {String(u.id).slice(0, 8)}</div>
                  </div>
                </div>
              </List.Item>
            )}
          />
        </div>
      </Card>

      <Card style={{ marginBottom: 16 }} title="Входящие запросы в друзья">
        {reqLoading ? (
          <Spin />
        ) : (
          <List
            dataSource={incoming}
            locale={{ emptyText: "Нет запросов" }}
            renderItem={(r) => (
              <List.Item
                actions={[
                  <Button key="a" type="primary" onClick={() => onAccept(r.id)}>Принять</Button>,
                  <Button key="d" danger onClick={() => onDecline(r.id)}>Отклонить</Button>,
                ]}
              >
                <div>
                  <div style={{ fontWeight: 600 }}>
                    {r.from_user ? `${r.from_user.nickname} (${r.from_user.email})` : r.from_user_id}
                  </div>
                  <div style={{ fontSize: 12, opacity: 0.7 }}>{r.created_at ? new Date(r.created_at).toLocaleString() : ""}</div>
                </div>
              </List.Item>
            )}
          />
        )}
      </Card>

      <Card style={{ marginBottom: 16 }} title="Отправленные запросы">
        {outLoading ? (
          <Spin />
        ) : (
          <List
            dataSource={outgoing}
            locale={{ emptyText: "Нет отправленных запросов" }}
            renderItem={(r) => (
              <List.Item
                actions={[
                  <Button key="c" danger onClick={() => onCancelOutgoing(r.id)}>Cancel</Button>,
                ]}
              >
                <div>
                  <div style={{ fontWeight: 600 }}>
                    {r.to_user ? `${r.to_user.nickname} (${r.to_user.email})` : r.to_user_id}
                  </div>
                  <div style={{ fontSize: 12, opacity: 0.7 }}>{r.created_at ? new Date(r.created_at).toLocaleString() : ""}</div>
                </div>
              </List.Item>
            )}
          />
        )}
      </Card>

      <Divider />

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <h3 style={{ margin: 0 }}>Посты друзей</h3>
        <Button onClick={loadPosts}>Обновить ленту</Button>
      </div>

      {loading ? (
        <Spin />
      ) : (
        <List
          dataSource={posts}
          locale={{ emptyText: "Пока нет постов друзей" }}
          renderItem={(p) => (
            <List.Item style={{ padding: 0 }}>
              <PostCard post={p} onReload={loadPosts} />
            </List.Item>
          )}
        />
      )}
    </div>
  );
}

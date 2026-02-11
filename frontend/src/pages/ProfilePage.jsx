import React, { useEffect, useState } from "react";
import {
  Card,
  Form,
  Input,
  Button,
  Upload,
  Spin,
  List,
  message,
  Space,
  Modal,
  Checkbox,
  Avatar,
  Divider,
} from "antd";
import { UploadOutlined } from "@ant-design/icons";
import {
  me,
  listMyPosts,
  createPost,
  deletePost,
  getMyProfile,
  updateMyProfile,
  uploadMyAvatar,
  deleteMyAvatar,
  updatePost,
  listPostComments,
  addPostComment,
} from "../api.js";

function PostCard({ post, onEdit, onDelete, onReload }) {
  const [commentsOpen, setCommentsOpen] = useState(false);
  const [commentsLoading, setCommentsLoading] = useState(false);
  const [comments, setComments] = useState([]);
  const [commentText, setCommentText] = useState("");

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

  return (
    <Card style={{ marginBottom: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
        <div style={{ fontSize: 12, opacity: 0.7 }}>
          Post #{post.id} • {new Date(post.created_at).toLocaleString()}
        </div>
        <Space>
          <Button onClick={onToggleComments}>Comments ({post.comment_count || 0})</Button>
          <Button onClick={() => onEdit(post)}>Edit</Button>
          <Button danger onClick={() => onDelete(post.id)}>Delete</Button>
        </Space>
      </div>

      <div style={{ marginTop: 10, whiteSpace: "pre-wrap" }}>{post.text}</div>

      {post.media_url && (
        <div style={{ marginTop: 12 }}>
          <img alt="media" src={post.media_url} style={{ maxWidth: "100%", borderRadius: 12 }} />
        </div>
      )}

      {post.original_post && (
        <div style={{ marginTop: 12, padding: 12, border: "1px solid rgba(0,0,0,0.08)", borderRadius: 8 }}>
          <div style={{ fontSize: 12, opacity: 0.7 }}>Original post #{post.original_post.id}</div>
          <div style={{ marginTop: 6, whiteSpace: "pre-wrap" }}>{post.original_post.text}</div>
          {post.original_post.media_url && (
            <div style={{ marginTop: 10 }}>
              <img alt="media" src={post.original_post.media_url} style={{ maxWidth: "100%", borderRadius: 8 }} />
            </div>
          )}
        </div>
      )}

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
    </Card>
  );
}

export default function ProfilePage() {
  const [loading, setLoading] = useState(true);
  const [posting, setPosting] = useState(false);
  const [items, setItems] = useState([]);
  const [userEmail, setUserEmail] = useState("");

  // profile
  const [nickname, setNickname] = useState("");
  const [avatarUrl, setAvatarUrl] = useState(null);
  const [avatarUploading, setAvatarUploading] = useState(false);

  // create post upload
  const [fileList, setFileList] = useState([]);

  // edit modal
  const [editOpen, setEditOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [editPostId, setEditPostId] = useState(null);
  const [editText, setEditText] = useState("");
  const [editFileList, setEditFileList] = useState([]);
  const [removeMedia, setRemoveMedia] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const u = await me();
      setUserEmail(u.email);

      const p = await getMyProfile();
      setNickname(p.nickname || "");
      setAvatarUrl(p.avatar_url || null);

      const data = await listMyPosts(50, 0);
      setItems(data.items || []);
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось загрузить профиль");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const onFinish = async (values) => {
    setPosting(true);
    try {
      const file = fileList?.[0]?.originFileObj || null;
      await createPost({ text: values.text || "", file });
      message.success("Пост создан");
      setFileList([]);
      await load();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось создать пост");
    } finally {
      setPosting(false);
    }
  };

  const onDelete = async (id) => {
    try {
      await deletePost(id);
      message.success("Удалено");
      await load();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось удалить");
    }
  };

  const openEdit = (post) => {
    setEditPostId(post.id);
    setEditText(post.text || "");
    setEditFileList([]);
    setRemoveMedia(false);
    setEditOpen(true);
  };

  const doEdit = async () => {
    if (!editPostId) return;
    setEditing(true);
    try {
      const file = editFileList?.[0]?.originFileObj || null;
      await updatePost(editPostId, { text: editText, file, removeMedia });
      message.success("Сохранено");
      setEditOpen(false);
      await load();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось обновить пост");
    } finally {
      setEditing(false);
    }
  };

  const saveNickname = async () => {
    try {
      const n = (nickname || "").trim();
      if (n.length < 3) {
        message.error("Nickname должен быть минимум 3 символа");
        return;
      }
      await updateMyProfile(n);
      message.success("Профиль обновлён");
      await load();
    } catch (e) {
      if (e?.response?.status === 409) message.error("Nickname уже занят");
      else message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось обновить профиль");
    }
  };

  const onAvatarUpload = async ({ fileList }) => {
    const f = fileList?.[0]?.originFileObj;
    if (!f) return;
    setAvatarUploading(true);
    try {
      const res = await uploadMyAvatar(f);
      setAvatarUrl(res.avatar_url || null);
      message.success("Аватар обновлён");
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось загрузить аватар");
    } finally {
      setAvatarUploading(false);
    }
  };

  const onAvatarDelete = async () => {
    try {
      await deleteMyAvatar();
      setAvatarUrl(null);
      message.success("Аватар удалён");
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось удалить аватар");
    }
  };

  if (loading) return <div style={{ padding: 24 }}><Spin /></div>;

  return (
    <div style={{ padding: 24, maxWidth: 980 }}>
      <h2>Профиль</h2>
      <div style={{ marginBottom: 16, opacity: 0.8 }}>Вы вошли как: {userEmail}</div>

      <Card title="Настройки профиля" style={{ marginBottom: 16 }}>
        <div style={{ display: "flex", gap: 16, alignItems: "center", flexWrap: "wrap" }}>
          <Avatar size={72} src={avatarUrl || undefined}>
            {(nickname || userEmail || "?").slice(0, 1).toUpperCase()}
          </Avatar>

          <div style={{ minWidth: 320 }}>
            <div style={{ marginBottom: 8, fontSize: 12, opacity: 0.7 }}>Nickname</div>
            <Space.Compact style={{ width: "100%" }}>
              <Input value={nickname} onChange={(e) => setNickname(e.target.value)} />
              <Button type="primary" onClick={saveNickname}>Save</Button>
            </Space.Compact>

            <div style={{ marginTop: 12 }}>
              <Space>
                <Upload beforeUpload={() => false} maxCount={1} showUploadList={false} accept="image/*" onChange={onAvatarUpload}>
                  <Button icon={<UploadOutlined />} loading={avatarUploading}>Upload avatar</Button>
                </Upload>
                <Button danger onClick={onAvatarDelete} disabled={!avatarUrl}>Remove</Button>
              </Space>
            </div>
          </div>
        </div>
      </Card>

      <Card title="Создать пост" style={{ marginBottom: 16 }}>
        <Form layout="vertical" onFinish={onFinish}>
          <Form.Item name="text" label="Текст" rules={[{ required: false }]}>
            <Input.TextArea rows={4} placeholder="Что нового?" />
          </Form.Item>

          <Form.Item label="Файл (изображение)">
            <Upload
              beforeUpload={() => false}
              fileList={fileList}
              onChange={({ fileList }) => setFileList(fileList.slice(-1))}
              accept="image/*"
              maxCount={1}
            >
              <Button icon={<UploadOutlined />}>Выбрать файл</Button>
            </Upload>
          </Form.Item>

          <Button type="primary" htmlType="submit" loading={posting}>
            Создать
          </Button>
        </Form>
      </Card>

      <h3>Мои посты</h3>
      <List
        dataSource={items}
        renderItem={(post) => (
          <List.Item style={{ padding: 0, border: 0 }}>
            <PostCard post={post} onEdit={openEdit} onDelete={onDelete} onReload={load} />
          </List.Item>
        )}
      />

      <Modal
        open={editOpen}
        title={editPostId ? `Edit post #${editPostId}` : "Edit post"}
        onCancel={() => setEditOpen(false)}
        onOk={doEdit}
        okText="Save"
        confirmLoading={editing}
      >
        <div style={{ marginBottom: 8, opacity: 0.7 }}>Text</div>
        <Input.TextArea rows={4} value={editText} onChange={(e) => setEditText(e.target.value)} />

        <div style={{ marginTop: 12 }}>
          <Upload
            beforeUpload={() => false}
            fileList={editFileList}
            onChange={({ fileList }) => setEditFileList(fileList.slice(-1))}
            accept="image/*"
            maxCount={1}
          >
            <Button icon={<UploadOutlined />}>Replace image</Button>
          </Upload>
        </div>

        <div style={{ marginTop: 12 }}>
          <Checkbox checked={removeMedia} onChange={(e) => setRemoveMedia(e.target.checked)}>
            Remove current image
          </Checkbox>
        </div>
      </Modal>
    </div>
  );
}

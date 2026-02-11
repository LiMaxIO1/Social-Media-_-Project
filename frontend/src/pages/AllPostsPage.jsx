import React, { useEffect, useState } from "react";
import {
  Card,
  List,
  Spin,
  message,
  Button,
  Space,
  Modal,
  Input,
  Divider,
  Upload,
  Tag,
} from "antd";
import { UploadOutlined } from "@ant-design/icons";
import {
  listAllPosts,
  reportPost,
  likePost,
  unlikePost,
  listPostComments,
  addPostComment,
  createPost,
} from "../api.js";

function OriginalBlock({ original }) {
  if (!original) return null;
  return (
    <div style={{ marginTop: 10, padding: 12, border: "1px solid rgba(0,0,0,0.08)", borderRadius: 8 }}>
      <div style={{ fontSize: 12, opacity: 0.7 }}>Repost of post #{original.id}</div>
      <div style={{ marginTop: 6, whiteSpace: "pre-wrap" }}>{original.text}</div>
      {original.media_url && (
        <div style={{ marginTop: 10 }}>
          <img
            alt="media"
            src={original.media_url}
            style={{ maxWidth: "100%", borderRadius: 10, border: "1px solid rgba(0,0,0,0.06)" }}
          />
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

  const [reportOpen, setReportOpen] = useState(false);
  const [reportReason, setReportReason] = useState("");

  const [repostOpen, setRepostOpen] = useState(false);
  const [repostText, setRepostText] = useState("");
  const [repostFiles, setRepostFiles] = useState([]);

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

  useEffect(() => {
    if (commentsOpen) loadComments();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [commentsOpen]);

  const onLikeToggle = async () => {
    try {
      if (post.liked_by_me) await unlikePost(post.id);
      else await likePost(post.id);
      await onReload();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось поставить лайк");
    }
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
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось отправить комментарий");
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

  return (
    <Card style={{ marginBottom: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
        <div style={{ fontSize: 12, opacity: 0.7 }}>
          Post #{post.id} • {new Date(post.created_at).toLocaleString()}
          {post.original_post_id ? <Tag style={{ marginLeft: 8 }}>repost</Tag> : null}
        </div>
        <Space>
          <Button onClick={() => setRepostOpen(true)}>Repost</Button>
          <Button onClick={() => setReportOpen(true)} danger>
            Report
          </Button>
          <Button type={post.liked_by_me ? "primary" : "default"} onClick={onLikeToggle}>
            Like ({post.like_count || 0})
          </Button>
          <Button onClick={() => setCommentsOpen((v) => !v)}>
            Comments ({post.comment_count || 0})
          </Button>
        </Space>
      </div>

      <div style={{ marginTop: 10, whiteSpace: "pre-wrap" }}>{post.text}</div>

      {post.media_url && (
        <div style={{ marginTop: 12 }}>
          <img
            alt="media"
            src={post.media_url}
            style={{ maxWidth: "100%", borderRadius: 12, border: "1px solid rgba(0,0,0,0.06)" }}
          />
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
                      {new Date(c.created_at).toLocaleString()}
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
        title={`Report post #${post.id}`}
        open={reportOpen}
        onCancel={() => setReportOpen(false)}
        onOk={onReport}
        okText="Отправить"
      >
        <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 8 }}>
          Можно оставить причину (необязательно). Повторный репорт того же поста не ломает систему.
        </div>
        <Input.TextArea
          rows={4}
          value={reportReason}
          onChange={(e) => setReportReason(e.target.value)}
          placeholder="Причина..."
        />
      </Modal>

      <Modal
        title={`Repost post #${post.id}`}
        open={repostOpen}
        onCancel={() => setRepostOpen(false)}
        onOk={onRepost}
        okText="Репостнуть"
      >
        <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 8 }}>
          Репост = новый пост, который ссылается на оригинал. Комментарий обязателен.
        </div>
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
    </Card>
  );
}

export default function AllPostsPage() {
  const [loading, setLoading] = useState(true);
  const [items, setItems] = useState([]);

  // create post modal
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [fileList, setFileList] = useState([]);
  const [posting, setPosting] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const data = await listAllPosts(30, 0);
      setItems(data.items || []);
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось загрузить посты");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const create = async () => {
    const t = text.trim();
    if (!t && fileList.length === 0) {
      message.error("Нужно текст или фото");
      return;
    }
    setPosting(true);
    try {
      const file = fileList.length ? fileList[0].originFileObj : null;
      await createPost({ text: t, file });
      message.success("Пост создан");
      setOpen(false);
      setText("");
      setFileList([]);
      await load();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось создать пост");
    } finally {
      setPosting(false);
    }
  };

  return (
    <div style={{ padding: 24, maxWidth: 950 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
        <h2 style={{ margin: 0 }}>Все посты</h2>
        <Space>
          <Button onClick={load}>Обновить</Button>
          <Button type="primary" onClick={() => setOpen(true)}>
            Создать пост
          </Button>
        </Space>
      </div>

      <div style={{ marginTop: 16 }}>
        {loading ? (
          <Spin />
        ) : (
          <List
            dataSource={items}
            locale={{ emptyText: "Постов нет" }}
            renderItem={(p) => (
              <List.Item style={{ padding: 0 }}>
                <PostCard post={p} onReload={load} />
              </List.Item>
            )}
          />
        )}
      </div>

      <Modal
        title="Создать пост"
        open={open}
        onCancel={() => setOpen(false)}
        onOk={create}
        okText="Создать"
        confirmLoading={posting}
      >
        <Input.TextArea
          rows={4}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Текст поста..."
        />
        <div style={{ marginTop: 12 }}>
          <Upload
            beforeUpload={() => false}
            fileList={fileList}
            onChange={({ fileList }) => setFileList(fileList.slice(-1))}
            maxCount={1}
          >
            <Button icon={<UploadOutlined />}>Фото (опционально)</Button>
          </Upload>
        </div>
      </Modal>
    </div>
  );
}

import React, { useEffect, useState } from "react";
import { Card, List, Button, Spin, message, Tag, Space, Avatar } from "antd";
import { listOpenPostReports, resolvePostReport } from "../api.js";

export default function AdminReportsPage() {
  const [loading, setLoading] = useState(true);
  const [items, setItems] = useState([]);
  const [busyId, setBusyId] = useState(null);

  const load = async () => {
    setLoading(true);
    try {
      const data = await listOpenPostReports(100, 0);
      setItems(data.items || []);
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось загрузить reports");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const resolve = async (id, action) => {
    setBusyId(id + ":" + action);
    try {
      await resolvePostReport(id, action);
      message.success("Готово");
      await load();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось выполнить");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div style={{ padding: 24, maxWidth: 1100 }}>
      <h2>Admin: Reports</h2>
      <Card>
        {loading ? (
          <Spin />
        ) : (
          <List
            dataSource={items}
            locale={{ emptyText: "Нет open reports" }}
            renderItem={(r) => {
              const reporter = r.reporter;
              const post = r.post;
              const author = post?.author;

              return (
                <List.Item
                  style={{ alignItems: "flex-start" }}
                  actions={[
                    <Button
                      key="d"
                      onClick={() => resolve(r.id, "dismiss")}
                      loading={busyId === (r.id + ":dismiss")}
                    >
                      Dismiss
                    </Button>,
                    <Button
                      key="x"
                      danger
                      onClick={() => resolve(r.id, "delete")}
                      loading={busyId === (r.id + ":delete")}
                    >
                      Delete post
                    </Button>,
                  ]}
                >
                  <div style={{ width: "100%" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                      <div style={{ fontWeight: 700 }}>
                        report #{r.id} <Tag>{r.status}</Tag>
                      </div>
                      <div style={{ fontSize: 12, opacity: 0.7 }}>
                        {r.created_at ? new Date(r.created_at).toLocaleString() : ""}
                      </div>
                    </div>

                    <div style={{ marginTop: 10, display: "flex", gap: 16, flexWrap: "wrap" }}>
                      <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
                        <Avatar src={reporter?.avatar_url || undefined}>
                          {(reporter?.nickname || "?").slice(0, 1).toUpperCase()}
                        </Avatar>
                        <div>
                          <div style={{ fontWeight: 600 }}>Reporter</div>
                          <div style={{ fontSize: 12, opacity: 0.75 }}>
                            {reporter ? `${reporter.nickname} (${reporter.email})` : "—"}
                          </div>
                        </div>
                      </div>

                      <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
                        <Avatar src={author?.avatar_url || undefined}>
                          {(author?.nickname || "?").slice(0, 1).toUpperCase()}
                        </Avatar>
                        <div>
                          <div style={{ fontWeight: 600 }}>Author</div>
                          <div style={{ fontSize: 12, opacity: 0.75 }}>
                            {author ? `${author.nickname} (${author.email})` : "—"}
                          </div>
                        </div>
                      </div>

                      <div style={{ flex: 1, minWidth: 260 }}>
                        <div style={{ fontWeight: 600 }}>Reason</div>
                        <div style={{ fontSize: 12, opacity: 0.8, whiteSpace: "pre-wrap" }}>
                          {r.reason ? r.reason : "—"}
                        </div>
                      </div>
                    </div>

                    <div style={{ marginTop: 12, padding: 12, borderRadius: 12, background: "rgba(0,0,0,0.02)" }}>
                      <div style={{ fontWeight: 600, marginBottom: 6 }}>
                        Post #{post?.id} {post?.created_at && <span style={{ fontSize: 12, opacity: 0.65 }}>• {new Date(post.created_at).toLocaleString()}</span>}
                      </div>
                      <div style={{ whiteSpace: "pre-wrap", marginBottom: 10 }}>
                        {post?.text || "—"}
                      </div>
                      {post?.media_url ? (
                        <img
                          src={post.media_url}
                          alt="reported"
                          style={{ maxWidth: 360, borderRadius: 12, border: "1px solid rgba(0,0,0,0.08)" }}
                        />
                      ) : null}
                    </div>
                  </div>
                </List.Item>
              );
            }}
          />
        )}
      </Card>
    </div>
  );
}

import React, { useEffect, useMemo, useState } from "react";
import { Card, List, Spin, message, Tag, Input, Button, Space, Avatar } from "antd";
import { adminListUsers, adminSetUserActive } from "../api.js";

export default function AdminUsersPage() {
  const [loading, setLoading] = useState(true);
  const [items, setItems] = useState([]);
  const [q, setQ] = useState("");
  const [busyId, setBusyId] = useState(null);

  const load = async () => {
    setLoading(true);
    try {
      const data = await adminListUsers();
      setItems(data.items || []);
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось загрузить пользователей");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const filtered = useMemo(() => {
    const qq = q.trim().toLowerCase();
    if (!qq) return items;
    return items.filter((u) =>
      (u.nickname || "").toLowerCase().includes(qq) ||
      (u.email || "").toLowerCase().includes(qq) ||
      String(u.id || "").toLowerCase().includes(qq)
    );
  }, [items, q]);

  const toggleActive = async (u) => {
    setBusyId(u.id);
    try {
      await adminSetUserActive(u.id, !u.is_active);
      message.success("Обновлено");
      await load();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось изменить статус");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div style={{ padding: 24, maxWidth: 1000 }}>
      <h2>Admin: People</h2>
      <Card>
        <div style={{ marginBottom: 12 }}>
          <Space.Compact style={{ width: "100%" }}>
            <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Поиск: nickname / email / id" />
            <Button onClick={load}>Обновить</Button>
          </Space.Compact>
        </div>

        {loading ? (
          <Spin />
        ) : (
          <List
            dataSource={filtered}
            locale={{ emptyText: "Пользователей нет" }}
            renderItem={(u) => (
              <List.Item
                actions={[
                  <Button
                    key="toggle"
                    onClick={() => toggleActive(u)}
                    loading={busyId === u.id}
                    danger={u.is_active}
                  >
                    {u.is_active ? "Deactivate" : "Activate"}
                  </Button>,
                ]}
              >
                <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
                  <Avatar src={u.avatar_url || undefined}>
                    {(u.nickname || u.email || "?").slice(0, 1).toUpperCase()}
                  </Avatar>

                  <div>
                    <div style={{ fontWeight: 600 }}>
                      {u.nickname} <span style={{ opacity: 0.65 }}>({u.email})</span>
                    </div>
                    <div style={{ fontSize: 12, opacity: 0.7 }}>id: {String(u.id).slice(0, 12)}...</div>
                    <div style={{ marginTop: 6 }}>
                      {u.is_superuser && <Tag color="gold">admin</Tag>}
                      {u.is_active ? <Tag color="green">active</Tag> : <Tag color="red">inactive</Tag>}
                      {u.is_verified ? <Tag color="blue">verified</Tag> : <Tag>unverified</Tag>}
                    </div>
                  </div>
                </div>
              </List.Item>
            )}
          />
        )}
      </Card>
    </div>
  );
}

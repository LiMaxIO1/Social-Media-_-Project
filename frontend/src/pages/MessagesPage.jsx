import React, { useEffect, useMemo, useRef, useState } from "react";
import { Card, List, Button, Input, Space, Spin, message, Tag, Avatar } from "antd";
import {
  me,
  getOrCreateChatWith,
  listChats,
  listChatMessages,
  sendChatMessage,
  searchUsers,
} from "../api.js";

function ChatRow({ item, active, onClick }) {
  const other = item.other_user;
  const title = other ? other.nickname : `Chat #${item.id}`;
  const desc = item.last_message_text ? item.last_message_text : "Сообщений нет";
  const when = item.last_message_at ? new Date(item.last_message_at).toLocaleString() : "";

  return (
    <div
      onClick={onClick}
      style={{
        padding: 10,
        borderRadius: 10,
        cursor: "pointer",
        background: active ? "rgba(24,144,255,0.12)" : "transparent",
      }}
    >
      <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
        <Avatar src={other?.avatar_url || undefined}>
          {(other?.nickname || "?").slice(0, 1).toUpperCase()}
        </Avatar>
        <div style={{ minWidth: 0, flex: 1 }}>
          <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
            <div style={{ fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
              {title} {other?.email && <Tag style={{ marginLeft: 8 }}>{other.email}</Tag>}
            </div>
            <div style={{ fontSize: 12, opacity: 0.65 }}>{when}</div>
          </div>
          <div style={{ fontSize: 12, opacity: 0.7, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
            {desc}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function MessagesPage() {
  const [loading, setLoading] = useState(true);
  const [chats, setChats] = useState([]);
  const [activeChat, setActiveChat] = useState(null);
  const [messagesLoading, setMessagesLoading] = useState(false);
  const [msgs, setMsgs] = useState([]);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);

  const [q, setQ] = useState("");
  const [searching, setSearching] = useState(false);
  const [results, setResults] = useState([]);

  const [myId, setMyId] = useState(null);
  const pollRef = useRef(null);

  const loadChats = async () => {
    const data = await listChats();
    setChats(data.items || []);
      const openId = localStorage.getItem("open_chat_id");
      if (openId) {
        const idNum = parseInt(openId, 10);
        const found = (data.items || []).find((c) => c.id === idNum);
        if (found) setActiveChat(found);
        localStorage.removeItem("open_chat_id");
      }
    // refresh active chat object if still exists
    if (activeChat) {
      const found = (data.items || []).find((c) => c.id === activeChat.id);
      if (found) setActiveChat(found);
    }
  };

  const loadMessages = async (chatId) => {
    setMessagesLoading(true);
    try {
      const data = await listChatMessages(chatId, 50, 0);
      // backend returns newest first -> reverse for UI
      const items = (data.items || []).slice().reverse();
      setMsgs(items);
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось загрузить сообщения");
    } finally {
      setMessagesLoading(false);
    }
  };

  const openChat = async (chat) => {
    setActiveChat(chat);
    await loadMessages(chat.id);

    // start polling
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(() => {
      loadMessages(chat.id);
      loadChats();
    }, 3000);
  };

  useEffect(() => {
    const init = async () => {
      setLoading(true);
      try {
        const u = await me();
        setMyId(u.id);
        await loadChats();
      } catch {
        // ignore
      } finally {
        setLoading(false);
      }
    };
    init();
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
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
    } catch (e) {
      message.error("Поиск не удался");
    } finally {
      setSearching(false);
    }
  };

  const startChat = async (u) => {
    try {
      const data = await getOrCreateChatWith(u.id);
      const chat = data.chat;
      await loadChats();
      await openChat(chat);
      message.success("Чат открыт");
    } catch (e) {
      message.error(
        e?.response?.data?.detail
          ? `Ошибка: ${e.response.data.detail}`
          : "Не удалось открыть чат (скорее всего вы не друзья)"
      );
    }
  };

  const send = async () => {
    if (!activeChat) return;
    const t = text.trim();
    if (!t) return;
    setSending(true);
    try {
      await sendChatMessage(activeChat.id, t);
      setText("");
      await loadMessages(activeChat.id);
      await loadChats();
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось отправить");
    } finally {
      setSending(false);
    }
  };

  const title = activeChat?.other_user ? activeChat.other_user.nickname : activeChat ? `Chat #${activeChat.id}` : "";

  return (
    <div style={{ padding: 24, maxWidth: 1100 }}>
      <h2>Сообщения (1 на 1)</h2>

      <div style={{ display: "grid", gridTemplateColumns: "380px 1fr", gap: 16 }}>
        <Card title="Чаты" style={{ minHeight: 560 }}>
          {loading ? (
            <Spin />
          ) : (
            <>
              <div style={{ maxHeight: 260, overflow: "auto", marginBottom: 12 }}>
                {chats.length === 0 ? (
                  <div style={{ opacity: 0.7 }}>Пока нет чатов. Найди друга ниже и открой чат.</div>
                ) : (
                  chats.map((c) => (
                    <ChatRow
                      key={c.id}
                      item={c}
                      active={activeChat?.id === c.id}
                      onClick={() => openChat(c)}
                    />
                  ))
                )}
              </div>

              <div style={{ marginTop: 12, borderTop: "1px solid rgba(0,0,0,0.06)", paddingTop: 12 }}>
                <div style={{ fontWeight: 600, marginBottom: 8 }}>Найти друга</div>
                <Space.Compact style={{ width: "100%" }}>
                  <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="ник или email" onPressEnter={onSearch} />
                  <Button onClick={onSearch} loading={searching}>Поиск</Button>
                </Space.Compact>

                <div style={{ marginTop: 10, maxHeight: 180, overflow: "auto" }}>
                  <List
                    dataSource={results}
                    renderItem={(u) => (
                      <List.Item
                        actions={[<Button key="chat" type="primary" onClick={() => startChat(u)}>Чат</Button>]}
                      >
                        <List.Item.Meta
                          avatar={
                            <Avatar src={u.avatar_url || undefined}>
                              {(u.nickname || "?").slice(0, 1).toUpperCase()}
                            </Avatar>
                          }
                          title={
                            <div>
                              {u.nickname} <Tag>{u.email}</Tag>
                            </div>
                          }
                          description={<div style={{ fontSize: 12, opacity: 0.7 }}>id: {String(u.id).slice(0, 8)}</div>}
                        />
                      </List.Item>
                    )}
                  />
                </div>
              </div>
            </>
          )}
        </Card>

        <Card
          title={activeChat ? `Чат: ${title}` : "Выберите чат"}
          style={{ minHeight: 560 }}
        >
          {!activeChat ? (
            <div style={{ opacity: 0.7 }}>Слева выбери чат или найди друга и нажми “Чат”.</div>
          ) : messagesLoading ? (
            <Spin />
          ) : (
            <>
              <div style={{ maxHeight: 410, overflow: "auto", paddingRight: 8 }}>
                {msgs.length === 0 ? (
                  <div style={{ opacity: 0.7 }}>Сообщений нет</div>
                ) : (
                  msgs.map((m) => {
                    const mine = myId && String(m.sender_id) === String(myId);
                    return (
                      <div
                        key={m.id}
                        style={{
                          marginBottom: 10,
                          display: "flex",
                          justifyContent: mine ? "flex-end" : "flex-start",
                        }}
                      >
                        <div
                          style={{
                            maxWidth: "78%",
                            padding: "10px 12px",
                            borderRadius: 12,
                            background: mine ? "rgba(24,144,255,0.15)" : "rgba(0,0,0,0.04)",
                          }}
                        >
                          <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 4 }}>
                            {mine ? "Вы" : (activeChat.other_user?.nickname || "Собеседник")} •{" "}
                            {new Date(m.created_at).toLocaleString()}
                          </div>
                          <div style={{ whiteSpace: "pre-wrap" }}>{m.text}</div>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>

              <div style={{ marginTop: 12 }}>
                <Space.Compact style={{ width: "100%" }}>
                  <Input
                    value={text}
                    onChange={(e) => setText(e.target.value)}
                    placeholder="Сообщение..."
                    onPressEnter={send}
                  />
                  <Button type="primary" onClick={send} loading={sending}>
                    Отправить
                  </Button>
                </Space.Compact>
                <div style={{ marginTop: 8, fontSize: 12, opacity: 0.65 }}>
                  DM доступен только друзьям. Если чат не создаётся — сначала добавь человека в друзья.
                </div>
              </div>
            </>
          )}
        </Card>
      </div>
    </div>
  );
}

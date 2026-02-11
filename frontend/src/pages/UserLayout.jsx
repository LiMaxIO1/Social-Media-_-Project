import React from "react";
import { Layout, Menu } from "antd";
import { Routes, Route, useLocation, useNavigate } from "react-router-dom";

import FriendsFeedPage from "./FriendsFeedPage.jsx";
import AllPostsPage from "./AllPostsPage.jsx";
import ProfilePage from "./ProfilePage.jsx";
import MessagesPage from "./MessagesPage.jsx";

const { Sider, Content } = Layout;

function Placeholder({ title }) {
  return (
    <div style={{ padding: 24 }}>
      <h2>{title}</h2>
      <p>Пока заглушка. Будет реализовано на следующих этапах.</p>
    </div>
  );
}

export default function UserLayout() {
  const nav = useNavigate();
  const { pathname } = useLocation();

  const items = [
    { key: "/app/friends", label: "Посты друзей" },
    { key: "/app/all", label: "Все посты" },
    { key: "/app/messages", label: "Сообщения" },
    { key: "/app/profile", label: "Профиль" },
  ];

  const selected = items.find((i) => pathname.startsWith(i.key))?.key || "/app/friends";

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider width={220}>
        <div style={{ color: "white", padding: 16, fontWeight: 700 }}>Social Media</div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selected]}
          items={items}
          onClick={(e) => nav(e.key)}
        />
        <div style={{ padding: 16 }}>
          <button
            onClick={() => {
              localStorage.removeItem("token");
              window.location.href = "/login";
            }}
            style={{ width: "100%" }}
          >
            Выйти
          </button>
        </div>
      </Sider>

      <Content>
        <Routes>
          <Route path="friends" element={<FriendsFeedPage />} />
          <Route path="all" element={<AllPostsPage />} />
          <Route path="messages" element={<MessagesPage />} />
          <Route path="profile" element={<ProfilePage />} />
        </Routes>
      </Content>
    </Layout>
  );
}

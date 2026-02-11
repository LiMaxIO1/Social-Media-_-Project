import React from "react";
import { Layout, Menu } from "antd";
import { Routes, Route, useLocation, useNavigate } from "react-router-dom";
import AdminReportsPage from "./AdminReportsPage.jsx";
import AdminUsersPage from "./AdminUsersPage.jsx";

const { Sider, Content } = Layout;

export default function AdminLayout() {
  const nav = useNavigate();
  const { pathname } = useLocation();

  const items = [
    { key: "/admin/reports", label: "Posts report" },
    { key: "/admin/users", label: "People" },
  ];

  const selected = items.find((i) => pathname.startsWith(i.key))?.key || "/admin/reports";

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider width={220}>
        <div style={{ color: "white", padding: 16, fontWeight: 700 }}>Admin</div>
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
          <Route path="reports" element={<AdminReportsPage />} />
          <Route path="users" element={<AdminUsersPage />} />
        </Routes>
      </Content>
    </Layout>
  );
}

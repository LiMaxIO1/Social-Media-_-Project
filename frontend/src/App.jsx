import React, { useEffect, useState } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import { Spin } from "antd";

import LoginPage from "./pages/LoginPage.jsx";
import RegisterPage from "./pages/RegisterPage.jsx";
import UserLayout from "./pages/UserLayout.jsx";
import AdminLayout from "./pages/AdminLayout.jsx";
import { me } from "./api.js";

function Protected({ children }) {
  const token = localStorage.getItem("token");
  if (!token) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState(null);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) { setLoading(false); return; }

    me()
      .then(setUser)
      .catch(() => {
        localStorage.removeItem("token");
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div style={{ padding: 32 }}><Spin /></div>;
  const isAdmin = !!user?.is_superuser;

  return (
    <Routes>
      <Route path="/" element={<Navigate to={isAdmin ? "/admin/reports" : "/app/friends"} replace />} />
      <Route path="/login" element={<LoginPage onLogin={setUser} />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/app/*" element={<Protected><UserLayout /></Protected>} />
      <Route path="/admin/*" element={<Protected><AdminLayout /></Protected>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

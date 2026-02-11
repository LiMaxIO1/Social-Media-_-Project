import React, { useState } from "react";
import { Card, Form, Input, Button, message } from "antd";
import { Link, useNavigate } from "react-router-dom";
import { login, me } from "../api.js";

export default function LoginPage({ onLogin }) {
  const nav = useNavigate();
  const [loading, setLoading] = useState(false);

  const onFinish = async (values) => {
    setLoading(true);
    try {
      const data = await login(values.email, values.password);
      localStorage.setItem("token", data.access_token);
      const user = await me();
      onLogin?.(user);
      message.success("Вход выполнен");
      nav("/");
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось войти");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: "grid", placeItems: "center", minHeight: "100vh", padding: 24 }}>
      <Card title="Вход" style={{ width: 380 }}>
        <Form layout="vertical" onFinish={onFinish}>
          <Form.Item name="email" label="Email" rules={[{ required: true, type: "email" }]}>
            <Input placeholder="user@example.com" />
          </Form.Item>
          <Form.Item name="password" label="Пароль" rules={[{ required: true }]}>
            <Input.Password />
          </Form.Item>
          <Button type="primary" htmlType="submit" block loading={loading}>
            Войти
          </Button>
        </Form>
        <div style={{ marginTop: 12 }}>
          Нет аккаунта? <Link to="/register">Регистрация</Link>
        </div>
        <div style={{ marginTop: 12, fontSize: 12, opacity: 0.8 }}>
          Admin: admin@example.com / Admin12345!
        </div>
      </Card>
    </div>
  );
}

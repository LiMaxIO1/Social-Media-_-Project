import React, { useState } from "react";
import { Card, Form, Input, Button, message } from "antd";
import { Link, useNavigate } from "react-router-dom";
import { register } from "../api.js";

export default function RegisterPage() {
  const nav = useNavigate();
  const [loading, setLoading] = useState(false);

  const onFinish = async (values) => {
    setLoading(true);
    try {
      await register(values.email, values.password);
      message.success("Регистрация успешна — теперь войдите");
      nav("/login");
    } catch (e) {
      message.error(e?.response?.data?.detail ? `Ошибка: ${e.response.data.detail}` : "Не удалось зарегистрироваться");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: "grid", placeItems: "center", minHeight: "100vh", padding: 24 }}>
      <Card title="Регистрация" style={{ width: 380 }}>
        <Form layout="vertical" onFinish={onFinish}>
          <Form.Item name="email" label="Email" rules={[{ required: true, type: "email" }]}>
            <Input placeholder="user@example.com" />
          </Form.Item>
          <Form.Item name="password" label="Пароль" rules={[{ required: true, min: 6 }]}>
            <Input.Password />
          </Form.Item>
          <Button type="primary" htmlType="submit" block loading={loading}>
            Создать аккаунт
          </Button>
        </Form>
        <div style={{ marginTop: 12 }}>
          Уже есть аккаунт? <Link to="/login">Вход</Link>
        </div>
      </Card>
    </div>
  );
}

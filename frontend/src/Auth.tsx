import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { ArrowUpRight, LockKeyhole } from "lucide-react";
import { AuthLayout, PasswordField } from "./PublicLayout";
import { Form, field } from "./ui";
import { json, request, type Session } from "./api";
import { portfolioDemo } from "./deployment";
export function Auth({ onSession }: { onSession: (s: Session) => void }) {
  const path = useLocation().pathname,
    nav = useNavigate(),
    signup = path === "/register";
  const [demoError, setDemoError] = useState("");
  if (portfolioDemo && signup) return <Navigate to="/login" replace />;
  return (
    <AuthLayout signup={signup}>
      <div className="auth-symbol">
        <LockKeyhole size={21} />
      </div>
      <span className="eyebrow">Your engineering workspace</span>
      <h1>{portfolioDemo ? "Explore the demo." : signup ? "Create your account." : "Welcome back."}</h1>
      <p className="auth-description">
        {portfolioDemo
          ? "Explore a read-only workspace with synthetic data. The full application is available locally."
          : signup
          ? "A shared place for your team’s next great build."
          : "Pick up the thread. Your workspace is waiting."}
      </p>
      {portfolioDemo && (
        <div>
          <button type="button" className="primary" onClick={async () => {
            setDemoError("");
            try {
              const session = await request<Session>("/auth/portfolio-demo", json("POST"));
              onSession(session);
              nav("/overview", { replace: true });
            } catch (error) {
              setDemoError(error instanceof Error ? error.message : "Demo unavailable");
            }
          }}>Explore read-only demo</button>
          {demoError && <p role="alert">{demoError}</p>}
        </div>
      )}
      {!portfolioDemo && <Form
        key={path}
        className="auth-form"
        submit={signup ? "Create account" : "Sign in"}
        onSave={async (data) => {
          const session = await request<Session>(
            signup ? "/auth/register" : "/auth/login",
            json("POST", {
              email: field(data, "email"),
              password: String(data.get("password")),
              ...(signup ? { name: field(data, "name") } : {}),
            }),
          );
          onSession(session);
          nav("/overview", { replace: true });
        }}
      >
        {signup && (
          <label>
            Name
            <input
              name="name"
              autoComplete="name"
              required
              maxLength={80}
              placeholder="Your name"
            />
          </label>
        )}
        <label>
          Email
          <input
            name="email"
            type="email"
            autoComplete="email"
            required
            placeholder="you@yourteam.com"
          />
        </label>
        <PasswordField
          label="Password"
          name="password"
          autoComplete={signup ? "new-password" : "current-password"}
          minLength={signup ? 12 : 1}
          hint={
            signup
              ? "Use at least 12 characters. A password manager can help."
              : undefined
          }
        />
      </Form>}
      {portfolioDemo ? null : signup ? (
        <p className="auth-switch">
          Already registered?{" "}
          <Link to="/login">
            Sign in
            <ArrowUpRight size={13} />
          </Link>
        </p>
      ) : (
        <>
          <div className="auth-links">
            <Link to="/forgot-password">Forgot password?</Link>
            <Link to="/verify-email">Verify email</Link>
          </div>
          <p className="auth-switch">
            New to DevCollab?{" "}
            <Link to="/register">
              Create an account
              <ArrowUpRight size={13} />
            </Link>
          </p>
        </>
      )}
    </AuthLayout>
  );
}

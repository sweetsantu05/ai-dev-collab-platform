import { Link, useLocation, useNavigate } from "react-router-dom";
import { ArrowUpRight, LockKeyhole } from "lucide-react";
import { AuthLayout, PasswordField } from "./PublicLayout";
import { Form, field } from "./ui";
import { json, request, type Session } from "./api";
export function Auth({ onSession }: { onSession: (s: Session) => void }) {
  const path = useLocation().pathname,
    nav = useNavigate(),
    signup = path === "/register";
  return (
    <AuthLayout signup={signup}>
      <div className="auth-symbol">
        <LockKeyhole size={21} />
      </div>
      <span className="eyebrow">Your engineering workspace</span>
      <h1>{signup ? "Create your account." : "Welcome back."}</h1>
      <p className="auth-description">
        {signup
          ? "A shared place for your team’s next great build."
          : "Pick up the thread. Your workspace is waiting."}
      </p>
      <Form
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
      </Form>
      {signup ? (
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

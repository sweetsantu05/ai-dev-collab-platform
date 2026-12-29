import { useState } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import { CheckCircle2, KeyRound } from "lucide-react";
import { AuthLayout, PasswordField } from "./PublicLayout";
import { Form, field } from "./ui";
import { json, request } from "./api";
import { portfolioDemo } from "./deployment";
export function Recovery() {
  const path = useLocation().pathname,
    forgot = path === "/forgot-password",
    verify = path === "/verify-email";
  const [done, setDone] = useState(false);
  const title = forgot
    ? "Recover your account"
    : verify
      ? "Verify your email"
      : "Set a new password";
  if (portfolioDemo) return <Navigate to="/login" replace />;
  return (
    <AuthLayout>
      <div className="auth-symbol">
        <KeyRound size={21} />
      </div>
      <span className="eyebrow">Account access</span>
      <h1>{title}</h1>
      <p className="auth-description">
        {forgot
          ? "Let’s help you get back to your workspace."
          : verify
            ? "Use the one-time verification token issued for your account."
            : "Choose a new password with your one-time recovery token."}
      </p>
      {done ? (
        <div className="auth-success" role="status">
          <CheckCircle2 size={28} />
          <p>
            {forgot
              ? "If this address belongs to an account, recovery instructions have been sent."
              : verify
                ? "Email verified. You can accept workspace invitations."
                : "Password updated. Sign in with your new password."}
          </p>
        </div>
      ) : (
        <Form
          className="auth-form"
          submit={
            forgot
              ? "Send recovery instructions"
              : verify
                ? "Verify email"
                : "Reset password"
          }
          onSave={async (data) => {
            await request(
              forgot
                ? "/auth/password/forgot"
                : verify
                  ? "/auth/verify"
                  : "/auth/password/reset",
              json(
                "POST",
                forgot
                  ? { email: field(data, "email") }
                  : {
                      token: field(data, "token"),
                      ...(!verify
                        ? { password: String(data.get("password")) }
                        : {}),
                    },
              ),
            );
            setDone(true);
          }}
        >
          {forgot ? (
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
          ) : (
            <label>
              One-time token
              <input
                name="token"
                required
                minLength={16}
                maxLength={128}
                autoComplete="off"
                spellCheck={false}
              />
            </label>
          )}
          {!forgot && !verify && (
            <PasswordField
              label="New password"
              name="password"
              minLength={12}
              autoComplete="new-password"
              hint="Use at least 12 characters. Existing sessions will be signed out."
            />
          )}
        </Form>
      )}
      <p className="auth-switch">
        <Link to="/login">Return to sign in</Link>
      </p>
      {forgot && (
        <Link className="recovery-token-link" to="/reset-password">
          I have a recovery token
        </Link>
      )}
    </AuthLayout>
  );
}

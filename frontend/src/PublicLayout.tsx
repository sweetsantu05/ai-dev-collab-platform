import { useId, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import {
  ArrowUpRight,
  Eye,
  EyeOff,
  GitBranch,
  ShieldCheck,
  Workflow,
} from "lucide-react";
import { Brand, Mark } from "./ui";
import { AppearanceMenu } from "./Appearance";
import "./styles/public.css";
import { portfolioDemo } from "./deployment";
export function PublicHeader({
  marketing = false,
  action = portfolioDemo
    ? { to: "/login", label: "Explore demo" }
    : { to: "/register", label: "Create account" },
}: {
  marketing?: boolean;
  action?: { to: string; label: string };
}) {
  return (
    <header className="public-nav liquid-navigation">
      <Link to="/" aria-label="DevCollab AI home">
        <Brand />
      </Link>
      {marketing && (
        <nav aria-label="Product navigation">
          <a href="#product">Product</a>
          <a href="#intelligence">Intelligence</a>
          <a href="#architecture">Architecture</a>
        </nav>
      )}
      <div className="public-nav-actions">
        <AppearanceMenu />
        {marketing && !portfolioDemo && (
          <Link className="public-signin" to="/login">
            Sign in
          </Link>
        )}
        <Link
          className={"ghost " + (marketing ? "marketing-start" : "")}
          to={action.to}
        >
          {action.label}
          <ArrowUpRight size={14} />
        </Link>
      </div>
    </header>
  );
}
export function AuthLayout({
  children,
  signup = false,
}: {
  children: ReactNode;
  signup?: boolean;
}) {
  return (
    <div className="auth-page">
      <a className="skip" href="#main">
        Skip to content
      </a>
      <PublicHeader
        action={
          portfolioDemo ? { to: "/", label: "Home" }
            : signup ? { to: "/login", label: "Sign in" }
            : { to: "/register", label: "Create account" }
        }
      />
      <main id="main" tabIndex={-1} className="auth-layout">
        <section className="auth-card solid-content">{children}</section>
        <section className="auth-aside" aria-label="About DevCollab">
          <div className="auth-geometry" aria-hidden="true">
            <span />
            <span />
            <div>
              <Mark />
            </div>
          </div>
          <span className="eyebrow">A shared space for better builds</span>
          <h2>
            Keep the whole
            <br />
            build in view.
          </h2>
          <p>
            From the first issue to the final review. Give your team a place to
            keep the context that matters.
          </p>
          <ul className="auth-benefits">
            <li>
              <Workflow size={18} />
              <span>Plan the work. Keep its context.</span>
            </li>
            <li>
              <GitBranch size={18} />
              <span>Understand code with cited sources.</span>
            </li>
            <li>
              <ShieldCheck size={18} />
              <span>Choose who sees what.</span>
            </li>
          </ul>
        </section>
      </main>
      <footer className="auth-footer">
        DevCollab Liquid <span>Build together. Ship smarter.</span>
      </footer>
    </div>
  );
}
export function PasswordField({
  label,
  name,
  minLength = 1,
  autoComplete = "current-password",
  hint,
}: {
  label: string;
  name: string;
  minLength?: number;
  autoComplete?: string;
  hint?: string;
}) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  return (
    <div className="password-field">
      <label htmlFor={id}>{label}</label>
      <div className="password-control">
        <input
          id={id}
          name={name}
          type={visible ? "text" : "password"}
          minLength={minLength}
          maxLength={256}
          autoComplete={autoComplete}
          required
          aria-describedby={hint ? id + "-hint" : undefined}
        />
        <button
          type="button"
          className="icon"
          aria-label={(visible ? "Hide " : "Show ") + label.toLowerCase()}
          aria-pressed={visible}
          onClick={() => setVisible(!visible)}
        >
          {visible ? <EyeOff size={17} /> : <Eye size={17} />}
        </button>
      </div>
      {hint && <small id={id + "-hint"}>{hint}</small>}
    </div>
  );
}

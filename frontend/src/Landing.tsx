import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Code2,
  Expand,
  FolderGit2,
  GitPullRequest,
  Layers3,
  LockKeyhole,
  MessagesSquare,
  ShieldCheck,
  Sparkles,
  SquareKanban,
  X,
} from "lucide-react";
import { Brand } from "./ui";
import { PublicHeader } from "./PublicLayout";
import { useAppearance } from "./Appearance";
import { portfolioDemo } from "./deployment";
import "./styles/marketing.css";
const previews = [
  {
    id: "overview",
    label: "Overview",
    description: "Workspace overview with actual project and issue counts",
    Icon: Layers3,
  },
  {
    id: "board",
    label: "Project board",
    description: "An ordered project board with synthetic engineering issues",
    Icon: SquareKanban,
  },
  {
    id: "messages",
    label: "Team messages",
    description: "A persistent team conversation in the engineering channel",
    Icon: MessagesSquare,
  },
];
const features = [
  {
    Icon: SquareKanban,
    title: "Plan with a clear head",
    text: "Projects, ordered boards and sprint scopes. Keep the next step visible without losing the bigger picture.",
  },
  {
    Icon: Code2,
    title: "Ask with the source in sight",
    text: "Explore questions grounded in indexed source and workspace knowledge. See the provider and the passages behind each answer.",
  },
  {
    Icon: GitPullRequest,
    title: "Make room for better reviews",
    text: "Submit code, follow the review lifecycle, and resolve or dismiss findings with their context intact.",
  },
  {
    Icon: MessagesSquare,
    title: "Keep the conversation connected",
    text: "Public and private channels, mentions, presence and read state that survives a reload.",
  },
  {
    Icon: FolderGit2,
    title: "Find your way through the code",
    text: "Browse approved repositories, index source snapshots and follow references back to files.",
  },
  {
    Icon: BookOpen,
    title: "Let knowledge compound",
    text: "Write Markdown, connect it to a project, and revisit immutable document revisions.",
  },
];
export default function Landing() {
  const { preferences } = useAppearance();
  const [selected, setSelected] = useState(0);
  const preview = previews[selected];
  const dialog = useRef<HTMLDialogElement>(null);
  const image = "/showcase/" + preview.id + "-" + preferences.theme + ".jpg";
  return (
    <div className="marketing-site">
      <a className="skip" href="#main">
        Skip to content
      </a>
      <PublicHeader marketing />
      <main id="main" tabIndex={-1}>
        <section className="marketing-hero" aria-labelledby="hero-title">
          <div className="hero-copy">
            <span className="edition-badge">
              <span aria-hidden="true" />
              Introducing DevCollab Liquid
            </span>
            <h1 id="hero-title">
              Great builds start
              <br />
              with shared <em>context.</em>
            </h1>
            <p>{portfolioDemo
              ? "Explore a read-only workspace with synthetic data. The complete application is available in the local Docker setup."
              : "Plan the work, understand the code, and keep the conversation connected. One considered workspace for your engineering team."}
            </p>
            <div className="actions">
              <Link className="primary" to={portfolioDemo ? "/login" : "/register"}>
                {portfolioDemo ? "Explore read-only demo" : "Create your workspace"}
                <ArrowUpRight size={17} />
              </Link>
              <a className="hero-secondary" href="#product">
                Explore the product
                <ArrowRight size={16} />
              </a>
            </div>
            <span className="hero-note">
              <ShieldCheck size={14} />
              Your workspace. Your processing choices.
            </span>
          </div>
          <div className="product-stage" id="product">
            <div className="preview-frame solid-content">
              <div className="preview-chrome">
                <span className="window-dots" aria-hidden="true">
                  <i />
                  <i />
                  <i />
                </span>
                <span>Orbit engineering</span>
                <span className="badge">Example workspace</span>
              </div>
              <button
                className="preview-open"
                aria-label={"View screenshot: " + preview.label}
                onClick={() => dialog.current?.showModal()}
              >
                <img
                  key={image}
                  src={image}
                  width={1440}
                  height={1000}
                  alt={preview.description}
                  fetchPriority="high"
                />
                <span className="preview-enlarge">
                  <Expand size={14} />
                  View screenshot
                </span>
              </button>
              <div
                className="preview-tabs segmented"
                role="group"
                aria-label="Product previews"
              >
                {previews.map(({ id, label, Icon }, index) => (
                  <button
                    key={id}
                    aria-pressed={selected === index}
                    onClick={() => setSelected(index)}
                  >
                    <Icon size={15} />
                    {label}
                  </button>
                ))}
              </div>
            </div>
            <p className="preview-caption">
              Actual interface. Synthetic example data.
            </p>
          </div>
        </section>
        <section
          className="marketing-features"
          id="intelligence"
          aria-labelledby="features-title"
        >
          <div className="marketing-section-head">
            <span className="eyebrow">The work belongs together</span>
            <h2 id="features-title">
              A little more connected.
              <br />A lot more considered.
            </h2>
            <p>
              Move between planning, code, conversations and knowledge without
              starting from scratch each time.
            </p>
          </div>
          <div className="feature-grid">
            {features.map(({ Icon, title, text }, index) => (
              <section key={title} className="feature-cell">
                <span className={"feature-icon tone-" + index}>
                  <Icon size={21} />
                </span>
                <h3>{title}</h3>
                <p>{text}</p>
              </section>
            ))}
          </div>
          <div className="provider-note">
            <Sparkles size={17} />
            <p>
              The included demo provider is clearly labeled. External AI
              processing requires configured credentials and your explicit
              consent.
            </p>
          </div>
        </section>
        <section
          className="architecture-section"
          id="architecture"
          aria-labelledby="architecture-title"
        >
          <div>
            <span className="eyebrow">Thoughtful by design</span>
            <h2 id="architecture-title">
              Clear boundaries.
              <br />
              Confidence in the details.
            </h2>
            <p>
              A developer workspace should make its choices understandable.
              Inspect the architecture, follow the source, and stay in control
              of what leaves your workspace.
            </p>
            <a
              className="hero-secondary"
              href="https://github.com/sweetsantu05/ai-dev-collab-platform/tree/feature/devcollab-initial-platform"
              target="_blank"
              rel="noreferrer noopener"
            >
              Explore the source
              <ArrowUpRight size={16} />
            </a>
          </div>
          <div className="security-stack">
            {[
              {
                Icon: Layers3,
                title: "Scoped by workspace",
                text: "Server-side membership and role checks protect workspace operations.",
              },
              {
                Icon: LockKeyhole,
                title: "Private by choice",
                text: "Private channels and assistant conversations have explicit access boundaries.",
              },
              {
                Icon: ShieldCheck,
                title: "Processing with permission",
                text: "External processing has consent controls, including fresh recovery confirmation.",
              },
            ].map(({ Icon, title, text }) => (
              <div className="security-item" key={title}>
                <Icon size={20} />
                <div>
                  <h3>{title}</h3>
                  <p>{text}</p>
                </div>
              </div>
            ))}
          </div>
        </section>
        <section className="marketing-cta">
          <span className="eyebrow">
            Start with the next thing worth building
          </span>
          <h2>Your team. In the same flow.</h2>
          <Link className="primary" to={portfolioDemo ? "/login" : "/register"}>
            {portfolioDemo ? "Explore read-only demo" : "Get started"}
            <ArrowUpRight size={17} />
          </Link>
        </section>
      </main>
      <footer className="marketing-footer">
        <div>
          <Link to="/" aria-label="DevCollab AI home">
            <Brand />
          </Link>
          <p>Build together. Ship smarter.</p>
        </div>
        <nav aria-label="Product resources">
          <a href="#product">Product</a>
          <a href="#architecture">Architecture</a>
          <a
            href="https://github.com/sweetsantu05/ai-dev-collab-platform/tree/feature/devcollab-initial-platform/docs/learning"
            target="_blank"
            rel="noreferrer noopener"
          >
            Learning notes
            <ArrowUpRight size={12} />
          </a>
          <Link to="/login">Sign in</Link>
        </nav>
        <small>DevCollab AI · Build with shared context.</small>
      </footer>
      <dialog
        ref={dialog}
        className="product-preview-dialog"
        aria-label="Product screenshot"
      >
        <div className="row">
          <div>
            <span className="eyebrow">Actual product capture</span>
            <h2>{preview.label}</h2>
          </div>
          <button
            className="icon"
            aria-label="Close preview"
            onClick={() => dialog.current?.close()}
          >
            <X size={20} />
          </button>
        </div>
        <img src={image} width={1440} height={1000} alt={preview.description} />
        <p className="caption">
          Synthetic audit workspace. This is a screenshot, not a live connected
          session.
        </p>
      </dialog>
    </div>
  );
}

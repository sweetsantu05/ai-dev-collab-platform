import {
  createContext,
  useContext,
  useLayoutEffect,
  useState,
  type ReactNode,
} from "react";
import { Check, SlidersHorizontal, Moon, Sun } from "lucide-react";
type Preferences = {
  theme: "light" | "dark";
  transparency: "system" | "reduced";
  motion: "system" | "reduced";
};
const Context = createContext<{
  preferences: Preferences;
  update: (next: Partial<Preferences>) => void;
} | null>(null);
function initial(): Preferences {
  try {
    return {
      theme:
        localStorage.getItem("devcollab-theme") === "dark" ? "dark" : "light",
      transparency:
        localStorage.getItem("devcollab-transparency") === "reduced"
          ? "reduced"
          : "system",
      motion:
        localStorage.getItem("devcollab-motion") === "reduced"
          ? "reduced"
          : "system",
    };
  } catch {
    return { theme: "light", transparency: "system", motion: "system" };
  }
}
export function AppearanceProvider({ children }: { children: ReactNode }) {
  const [preferences, setPreferences] = useState(initial);
  useLayoutEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = preferences.theme;
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content',preferences.theme==='dark'?'#0c0e17':'#f4f6fc');
    root.dataset.transparency = preferences.transparency;
    root.dataset.motion = preferences.motion;
    // Preference storage is optional in restricted/private browsing contexts.
    try {
      for (const [key, value] of Object.entries(preferences))
        localStorage.setItem("devcollab-" + key, value);
    } catch {
      /* Keep the current in-memory choice. */
    }
  }, [preferences]);
  return (
    <Context.Provider
      value={{
        preferences,
        update: (next) =>
          setPreferences((current) => ({ ...current, ...next })),
      }}
    >
      {children}
    </Context.Provider>
  );
}
export function useAppearance() {
  const value = useContext(Context);
  if (!value) throw new Error("AppearanceProvider is required");
  return value;
}
export function AppearanceMenu() {
  const { preferences, update } = useAppearance();
  return (
    <>
      <button
        className="icon liquid-control"
        aria-label="Appearance settings"
        popoverTarget="appearance-menu"
      >
        <SlidersHorizontal size={18} />
      </button>
      <div
        id="appearance-menu"
        popover="auto"
        className="frosted-overlay preference-popover"
      >
        <span className="eyebrow">Make yourself at home</span>
        <h2>Appearance</h2>
        <fieldset className="preference-field">
          <legend>Color theme</legend>
          <div className="segmented">
            {(["light", "dark"] as const).map((theme) => (
              <button
                key={theme}
                aria-pressed={preferences.theme === theme}
                onClick={() => update({ theme })}
              >
                {theme === "light" ? <Sun size={16} /> : <Moon size={16} />}{" "}
                {theme === "light" ? "Light" : "Dark"}
                {preferences.theme === theme && <Check size={14} />}
              </button>
            ))}
          </div>
        </fieldset>
        <label className="preference-toggle">
          <span>
            <b>Reduce transparency</b>
            <small>Use opaque navigation and overlays.</small>
          </span>
          <input
            type="checkbox"
            checked={preferences.transparency === "reduced"}
            onChange={(e) =>
              update({ transparency: e.target.checked ? "reduced" : "system" })
            }
          />
        </label>
        <label className="preference-toggle">
          <span>
            <b>Reduce motion</b>
            <small>Your system preference is always respected.</small>
          </span>
          <input
            type="checkbox"
            checked={preferences.motion === "reduced"}
            onChange={(e) =>
              update({ motion: e.target.checked ? "reduced" : "system" })
            }
          />
        </label>
        <p className="caption">
          Saved on this device. Content surfaces always stay solid.
        </p>
      </div>
    </>
  );
}

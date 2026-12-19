import { useEffect, useState } from "react";
import "./App.css";

const API_BASE = "http://127.0.0.1:3000";

const LIKE_OPTIONS = [
  "Gaming",
  "Cozy Nights",
  "Tech Gadgets",
  "Coffee & Espresso",
  "Tea & Matcha",
  "Reading & Books",
  "Desk Setup",
  "Outdoor & Travel",
  "Fitness & Sports",
  "Indie Art & Music",
  "Cooking & Snacks",
  "Minimalist Style",
];

const OWN_OPTIONS = [
  "Mechanical Keyboard",
  "Wireless Earbuds",
  "Kindle / E-Reader",
  "Gaming Console",
  "Espresso Machine",
  "Smartwatch",
  "Insulated Tumbler",
  "Desk Lamp",
];

const HATE_OPTIONS = [
  "Scented Candles",
  "Perfume / Fragrance",
  "Clutter / Knickknacks",
  "Novelty Gag Gifts",
  "Crew Socks",
  "Extra Mugs",
  "Sugary Candy",
  "Loud Neon Gadgets",
];

function toggleItem(list, item) {
  return list.includes(item) ? list.filter((x) => x !== item) : [...list, item];
}

export default function App() {
  const [activeTab, setActiveTab] = useState("test"); // "setup" | "test"

  // Phase 1: Profile Builder state (Hugo)
  const [profileName, setProfileName] = useState("Hugo");
  const [circleName, setCircleName] = useState("Winter Crew");
  const [likes, setLikes] = useState(["Gaming", "Cozy Nights", "Tech Gadgets"]);
  const [owns, setOwns] = useState(["Mechanical Keyboard"]);
  const [hates, setHates] = useState(["Scented Candles", "Clutter / Knickknacks"]);
  const [likesExtra, setLikesExtra] = useState("");
  const [ownsExtra, setOwnsExtra] = useState("");
  const [hatesExtra, setHatesExtra] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState("");
  const [saveError, setSaveError] = useState("");

  // Phase 2: Gift Tester state (Jake)
  const [profiles, setProfiles] = useState([]);
  const [recipientId, setRecipientId] = useState("");
  const [giftIdea, setGiftIdea] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [testError, setTestError] = useState("");

  async function fetchProfiles(preferredId = "") {
    try {
      const res = await fetch(`${API_BASE}/profiles`);
      const data = await res.json();
      const list = data.profiles || [];
      setProfiles(list);
      if (preferredId && list.some((p) => p.id === preferredId)) {
        setRecipientId(preferredId);
      } else if (!recipientId && list.length > 0) {
        setRecipientId(list[0].id);
      }
    } catch {
      setTestError("Could not load profiles. Is backend/local_server.py running?");
    }
  }

  useEffect(() => {
    fetchProfiles();
  }, []);

  async function handleSaveProfile(e) {
    e.preventDefault();
    if (!profileName.trim()) {
      setSaveError("Please enter a name.");
      return;
    }

    setSaving(true);
    setSaveError("");
    setSaveMessage("");

    try {
      const res = await fetch(`${API_BASE}/profiles`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: profileName.trim(),
          circle: circleName.trim() || "Friend Circle",
          likes,
          owns,
          hates,
          likes_text: likesExtra.trim(),
          owns_text: ownsExtra.trim(),
          hates_text: hatesExtra.trim(),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to save profile");

      setSaveMessage(`Saved ${data.profile.name}'s private profile to ${data.profile.circle}.`);
      await fetchProfiles(data.profile.id);
    } catch (err) {
      setSaveError(err.message || "Could not reach backend/local_server.py.");
    } finally {
      setSaving(false);
    }
  }

  async function runScore(ideaToTest) {
    const cleanIdea = ideaToTest.trim();
    if (!cleanIdea || !recipientId) return;

    setLoading(true);
    setTestError("");

    try {
      const res = await fetch(`${API_BASE}/score`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recipient_id: recipientId,
          gift_idea: cleanIdea,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Something went wrong");
      setResult(data);
    } catch {
      setTestError("Could not reach the Giftrix API. Is local_server.py running?");
    } finally {
      setLoading(false);
    }
  }

  function handleScoreSubmit(e) {
    e.preventDefault();
    runScore(giftIdea);
  }

  function handlePivotClick(pivot) {
    setGiftIdea(pivot);
    runScore(pivot);
  }

  function getScoreColor(score, status) {
    if (status === "needs_clarification" || score === null) return "#94a3b8";
    if (score >= 75) return "#34d399";
    if (score >= 45) return "#fbbf24";
    return "#fb7185";
  }

  const scoreColor = result
    ? getScoreColor(result.giftrix_score, result.status)
    : "#64748b";
  const hasScore = result && result.giftrix_score !== null;

  return (
    <div className="page">
      <div className="card">
        <header className="header">
          <span className="badge">Zero-Spoiler Gift Lab</span>
          <h1>Giftrix</h1>
          <p className="subtitle">
            Phase 1: build your private taste profile. Phase 2: friends test gift ideas without peeking.
          </p>
        </header>

        <div className="tabs">
          <button
            type="button"
            className={`tab-btn ${activeTab === "setup" ? "active" : ""}`}
            onClick={() => setActiveTab("setup")}
          >
            1. My Profile (Setup)
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === "test" ? "active" : ""}`}
            onClick={() => {
              setActiveTab("test");
              fetchProfiles(recipientId);
            }}
          >
            2. Test a Gift
          </button>
        </div>

        {activeTab === "setup" && (
          <form onSubmit={handleSaveProfile} className="setup-form">
            <div className="row-2">
              <div className="field">
                <label>Your Name</label>
                <input
                  type="text"
                  value={profileName}
                  onChange={(e) => setProfileName(e.target.value)}
                  placeholder="e.g. Hugo"
                />
              </div>
              <div className="field">
                <label>Friend Circle</label>
                <input
                  type="text"
                  value={circleName}
                  onChange={(e) => setCircleName(e.target.value)}
                  placeholder="e.g. Winter Crew"
                />
              </div>
            </div>

            <div className="check-section">
              <div className="section-title likes">Likes &amp; Vibes</div>
              <div className="chip-grid">
                {LIKE_OPTIONS.map((item) => (
                  <label
                    key={item}
                    className={`check-chip ${likes.includes(item) ? "checked-like" : ""}`}
                  >
                    <input
                      type="checkbox"
                      checked={likes.includes(item)}
                      onChange={() => setLikes(toggleItem(likes, item))}
                    />
                    {item}
                  </label>
                ))}
              </div>
              <input
                type="text"
                className="extra-input"
                value={likesExtra}
                onChange={(e) => setLikesExtra(e.target.value)}
                placeholder="Extra likes (optional, e.g. vinyl records, mechanical pencils)"
              />
            </div>

            <div className="check-section">
              <div className="section-title owns">Already Owns</div>
              <div className="chip-grid">
                {OWN_OPTIONS.map((item) => (
                  <label
                    key={item}
                    className={`check-chip ${owns.includes(item) ? "checked-own" : ""}`}
                  >
                    <input
                      type="checkbox"
                      checked={owns.includes(item)}
                      onChange={() => setOwns(toggleItem(owns, item))}
                    />
                    {item}
                  </label>
                ))}
              </div>
              <input
                type="text"
                className="extra-input"
                value={ownsExtra}
                onChange={(e) => setOwnsExtra(e.target.value)}
                placeholder="Other items you already own (optional)"
              />
            </div>

            <div className="check-section">
              <div className="section-title hates">Hard Nos / Dealbreakers</div>
              <div className="chip-grid">
                {HATE_OPTIONS.map((item) => (
                  <label
                    key={item}
                    className={`check-chip ${hates.includes(item) ? "checked-hate" : ""}`}
                  >
                    <input
                      type="checkbox"
                      checked={hates.includes(item)}
                      onChange={() => setHates(toggleItem(hates, item))}
                    />
                    {item}
                  </label>
                ))}
              </div>
              <input
                type="text"
                className="extra-input"
                value={hatesExtra}
                onChange={(e) => setHatesExtra(e.target.value)}
                placeholder="Other dealbreakers (optional)"
              />
            </div>

            {saveError && <div className="error">{saveError}</div>}
            {saveMessage && <div className="success-banner">{saveMessage}</div>}

            <div className="setup-actions">
              <button type="submit" disabled={saving}>
                {saving ? "Saving..." : "Save Private Profile"}
              </button>
              <button
                type="button"
                className="secondary-btn"
                onClick={() => {
                  setActiveTab("test");
                  fetchProfiles(recipientId);
                }}
              >
                Go to Test a Gift →
              </button>
            </div>
          </form>
        )}

        {activeTab === "test" && (
          <div>
            {profiles.length === 0 ? (
              <div className="empty-state">
                No friend profiles saved yet. Switch to <strong>1. My Profile (Setup)</strong> to create Hugo's profile first.
              </div>
            ) : (
              <div className="recipients">
                {profiles.map((person) => (
                  <button
                    key={person.id}
                    type="button"
                    className={`pill ${recipientId === person.id ? "active" : ""}`}
                    onClick={() => {
                      setRecipientId(person.id);
                      setResult(null);
                    }}
                  >
                    <strong>{person.name}</strong>
                    <span>{person.circle}</span>
                  </button>
                ))}
              </div>
            )}

            <form onSubmit={handleScoreSubmit} className="form">
              <input
                type="text"
                placeholder="Try any gift idea (e.g. ps5, adidas, wool throw)..."
                value={giftIdea}
                onChange={(e) => setGiftIdea(e.target.value)}
              />
              <button
                type="submit"
                disabled={loading || !giftIdea.trim() || !recipientId}
              >
                {loading ? "Scoring..." : "Check Giftrix Score"}
              </button>
            </form>

            {testError && <div className="error">{testError}</div>}

            {result && (
              <div className="result">
                <div className="score-row">
                  <div>
                    <div className="label">
                      Giftrix Score
                      {typeof result.confidence === "number" && (
                        <span className="confidence-pill">
                          {Math.round(result.confidence * 100)}% confidence
                        </span>
                      )}
                    </div>
                    <div className="verdict" style={{ color: scoreColor }}>
                      {result.verdict}
                    </div>
                  </div>

                  {hasScore ? (
                    <div className="score-num" style={{ color: scoreColor }}>
                      {result.giftrix_score}
                      <span>/100</span>
                    </div>
                  ) : (
                    <div className="score-num muted">—</div>
                  )}
                </div>

                {hasScore && (
                  <div className="meter-track">
                    <div
                      className="meter-fill"
                      style={{
                        width: `${result.giftrix_score}%`,
                        backgroundColor: scoreColor,
                      }}
                    />
                  </div>
                )}

                <p className="reason">{result.reason}</p>

                {result.inferred_traits && result.inferred_traits.length > 0 && (
                  <div className="traits-box">
                    <span className="traits-label">Inferred traits:</span>
                    {result.inferred_traits.map((trait) => (
                      <span key={trait} className="trait-chip">
                        {trait}
                      </span>
                    ))}
                  </div>
                )}

                {result.pivots && result.pivots.length > 0 && (
                  <div className="pivots-box">
                    <div className="pivots-label">Spoiler-free pivots (click to test)</div>
                    <div className="pivots-list">
                      {result.pivots.map((pivot) => (
                        <button
                          key={pivot}
                          type="button"
                          className="pivot-chip"
                          onClick={() => handlePivotClick(pivot)}
                        >
                          {pivot} →
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                <div className="privacy-note">
                  Raw likes, owned items &amp; hard-nos stay hidden on the backend.
                  {result.engine && <span className="engine-tag">{result.engine}</span>}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
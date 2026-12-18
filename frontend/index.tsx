import { Lineage } from "./Lineage";
import React, { useState as state, useEffect as effect } from "react";
import { createRoot } from "react-dom/client";
import {
  Network,
  MessagesSquare,
  Files,
  Columns2,
  History,
  Bookmark,
  ChartNoAxesCombined,
  Database,
  Plus,
  ArrowUp,
  ArrowUpRight,
  ChevronRight,
  ChevronDown,
  PanelLeft,
  CalendarDays,
  Landmark,
  BookOpen,
  ShieldCheck,
  FileText,
  Download,
  X,
  RefreshCw,
  Sparkles,
  Search,
  Clock3,
  GitBranch,
  Check,
  Scale,
  Link2,
} from "lucide-react";
import "./style.css";
type Doc = {
  id: string;
  title: string;
  prior: string;
  known: string;
  effective: string;
  published: string;
  entity: string;
  source: string;
  provision?: string;
  recorded?: string;
  para?: string;
  body?: string;
  family: string;
  action: string;
  format: string;
  hash: string;
};
const nav = [
  "Research",
  "Documents",
  "Knowledge graph",
  "Compare",
  "History",
  "Saved research",
  "Evaluation",
  "Ingestion",
];
const icons = [
  MessagesSquare,
  Files,
  Network,
  Columns2,
  History,
  Bookmark,
  ChartNoAxesCombined,
  Database,
];
const date = (d: string) =>
  new Date(d + "T00:00:00").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
const addr = (d: Doc) =>
  "?id=" + encodeURIComponent(d.id) + "&known=" + d.known;
const read = (key) => JSON.parse(localStorage.getItem(key) || "[]");
async function api(url, data?) {
  let r = await fetch(
    "/api/" + url,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  if (!r.ok)
    throw Error(
      (await r.json()).error || "Unable to load the requested record.",
    );
  return r.json();
}
function Mark() {
  return (
    <svg
      width="36"
      height="39"
      viewBox="0 0 36 39"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
    >
      <path d="M3 11 18 2 33 11V28L18 37 3 28Z M3 11 18 20 33 11 M18 20V37 M3 28 18 2 33 28 3 28" />
      {[
        [3, 11],
        [18, 2],
        [33, 11],
        [3, 28],
        [33, 28],
        [18, 37],
        [18, 20],
      ].map(([x, y]) => (
        <circle key={x + "-" + y} cx={x} cy={y} r="2" fill="currentColor" />
      ))}
    </svg>
  );
}
function Source({ doc, para, close }) {
  const [parts, set] = state<any>(null);
  const [preview, view] = state(false),
    [raw, setRaw] = state(""),
    [sheet, seek] = state(0);
  effect(() => {
    const before = document.activeElement as HTMLElement;
    const drawer = document.querySelector(".drawer") as HTMLElement;
    drawer.querySelector("button").focus();
    const key = (e) => {
      if (e.key === "Escape") close();
      if (e.key === "Tab") {
        const controls = Array.from(
          drawer.querySelectorAll<HTMLElement>("button:not(:disabled),a"),
        );
        const first = controls[0],
          last = controls.at(-1);
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("keydown", key);
      before?.focus();
    };
  }, []);
  effect(() => {
    api("source" + addr(doc))
      .then(set)
      .catch(() => set({ error: true }));
  }, [doc]);
  return (
    <div className="veil" onClick={close}>
      <section
        role="dialog"
        aria-modal="true"
        aria-label="Source document"
        className="drawer"
        onClick={(e) => e.stopPropagation()}
      >
        <header>
          <b>Source document</b>
          <button aria-label="Close" onClick={close}>
            <X />
          </button>
        </header>
        <small>
          {doc.source === "fictional"
            ? "Fictional · Demo Financial Authority"
            : doc.source === "manual"
              ? "Manual import · Unverified"
              : "RBI archive · Review required"}
        </small>
        <h2>{doc.title}</h2>
        <p>
          {doc.id} · {doc.entity}
        </p>
        <p>
          Published {date(doc.published)}
          <br />
          Effective {date(doc.effective)}
          <br />
          Known since {date(doc.known)} {doc.recorded?.slice(11)}
        </p>
        {parts?.error
          ? "Source unavailable"
          : parts?.parts.map((p) => (
              <p className={p.para === para ? "highlight" : ""} key={p.para}>
                <b>§ {p.para}</b> {p.body}
              </p>
            )) || "Loading…"}
        <button
          onClick={() => {
            view(!preview);
            if (!preview && !parts?.pages)
              api("preview" + addr(doc))
                .then((x) => setRaw(x.raw))
                .catch(() => setRaw("Preview unavailable"));
          }}
        >
          <BookOpen />
          {preview ? "Hide original" : "Preview original"}
        </button>
        {preview &&
          (parts?.pages ? (
            <>
              <img
                width="100%"
                alt="Original PDF page"
                src={"/api/preview" + addr(doc) + "&page=" + sheet}
              />
              <div className="row">
                <button disabled={!sheet} onClick={() => seek(sheet - 1)}>
                  Previous
                </button>
                {sheet + 1} / {parts.pages}
                <button
                  disabled={sheet + 1 >= parts.pages}
                  onClick={() => seek(sheet + 1)}
                >
                  Next
                </button>
              </div>
            </>
          ) : (
            <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>
              {raw}
            </pre>
          ))}
        <a className="btn" href={"/api/file" + addr(doc)}>
          <Download />
          Original {doc.format.toUpperCase()}
        </a>
        {doc.source.startsWith("https://") && (
          <p>
            <a href={doc.source}>Open RBI source</a>
          </p>
        )}
        <p className="muted">SHA-256 · {doc.hash}</p>
        {parts?.chain.length > 1 && (
          <p>
            Version lineage
            <br />
            {parts.chain.map((x) => x.id).join(" ← ")}
          </p>
        )}
      </section>
    </div>
  );
}
function Diff({ a, b, open }) {
  const [rows, set] = state<any>(null);
  effect(() => {
    let ok = true;
    set(null);
    Promise.all([a, b].map((d) => api("source" + addr(d))))
      .then((r) => ok && set(r))
      .catch(() => ok && set([]));
    return () => {
      ok = false;
    };
  }, [a, b]);
  if (!rows?.length)
    return <p>{rows ? "Comparison unavailable" : "Loading versions…"}</p>;
  return (
    <div className="diff">
      {[a, b].map((d, i) => (
        <section className="paper" key={i}>
          <small>{d.id}</small>
          <h3>{date(d.effective)}</h3>
          {rows[i].parts.map((p) => {
            const other =
              rows[1 - i].parts
                .find((x) => x.para === p.para)
                ?.body.split(" ") || [];
            return (
              <p key={p.para}>
                § {p.para}{" "}
                {p.body
                  .split(" ")
                  .map((w, j) =>
                    other[j] === w ? w + " " : <mark key={j}>{w} </mark>,
                  )}
              </p>
            );
          })}
          <button onClick={() => open(d)}>
            View document <ArrowUpRight />
          </button>
        </section>
      ))}
    </div>
  );
}
function Graph({ versions, open, big = false }) {
  const [x, y, ...rest] = versions;
  if (!x) return null;
  const nodes = big ? versions : [x, y].filter(Boolean);
  return (
    <div className={"map " + (big ? "large" : "")}>
      {nodes.map((d, i) => (
        <React.Fragment key={d.id}>
          {i > 0 && (
            <span>
              ↑{" "}
              {nodes[i - 1].action === "Withdrawn" ? "withdraws" : "supersedes"}
            </span>
          )}
          <button onClick={() => open(d)}>
            <FileText />
            {d.id}
          </button>
          {big && d.action !== "Withdrawn" && (
            <div>
              {["4.1", "4.2"].map((p) => (
                <button key={p} onClick={() => open(d, p)}>
                  § {p}
                </button>
              ))}
            </div>
          )}
        </React.Fragment>
      ))}
    </div>
  );
}
function App() {
  const [catalog, setCatalog] = state<any>({ docs: [], entities: [] }),
    [page, setPage] = state(0),
    [menu, toggle] = state(innerWidth > 860),
    [src, show] = state<any>(),
    [busy, wait] = state(false),
    [error, fail] = state(""),
    [q, input] = state(""),
    [asof, setDay] = state("2025-06-01"),
    [known, setKnown] = state("2025-06-01"),
    [entity, setEntity] = state("Banks"),
    [turns, setTurns] = state<any[]>([]),
    [history, setHistory] = state<any[]>(read("history")),
    [saved, setSaved] = state<any[]>(read("saved")),
    [term, filter] = state(""),
    [scope, setScope] = state(""),
    [cutoff, setCut] = state(""),
    [family, choose] = state("DFA-101"),
    [left, L] = state(""),
    [right, R] = state(""),
    [report, reportSet] = state<any>(),
    [note, notice] = state(""),
    [advanced, expand] = state(false),
    [clock, time] = state("23:59"),
    [suite, switchSuite] = state("challenge"),
    [batch, more] = state(12);
  const metrics = suite === "challenge" ? report?.challenge : report;
  const docs: Doc[] = catalog.docs,
    latest = turns.at(-1),
    hits: Doc[] = latest?.hits || [],
    hit = hits[0],
    versions = docs
      .filter((d) => d.family === family)
      .sort(
        (a, b) =>
          b.effective.localeCompare(a.effective) || b.id.localeCompare(a.id),
      ),
    related = docs
      .filter(
        (d) =>
          d.family === hit?.family &&
          d.known <= latest.known &&
          (hit.provision
            ? catalog.events.some(
                (e) =>
                  e.id === d.id &&
                  e.provision === hit.provision &&
                  e.recorded <= latest.known + "T" + (latest.clock || "23:59"),
              )
            : d.published <= latest.asof) &&
          d.effective <= latest.asof,
      )
      .sort(
        (a, b) =>
          b.effective.localeCompare(a.effective) || b.id.localeCompare(a.id),
      ),
    a = versions.find((d) => d.id === left) || versions[1] || versions[0],
    b = versions.find((d) => d.id === right) || versions[0];
  const open = (doc, para = "") => show({ doc, para });
  function go(n) {
    setPage(n);
    fail("");
    if (innerWidth <= 860) toggle(false);
    window.scrollTo(0, 0);
    if (n === 6)
      api("evaluate")
        .then(reportSet)
        .catch((e) => fail(e.message));
  }
  function save(key, list) {
    localStorage.setItem(key, JSON.stringify(list));
    (key === "history" ? setHistory : setSaved)(list);
  }
  function resume(t) {
    setTurns(t);
    let v = t.at(-1);
    setDay(v.asof);
    setEntity(v.entity);
    setKnown(v.known);
    time(v.clock || "23:59");
    input("");
    go(0);
  }
  async function ask(question, initial = false) {
    if (!question.trim() || busy) return;
    wait(true);
    fail("");
    try {
      const args = {
        q: question,
        asof,
        known,
        entity,
        clock,
        previous: latest?.context || "",
      };
      const r = await api("ask", args);
      const t = [
        ...turns,
        {
          ...args,
          ...r,
          context: r.context || question,
          key: Date.now(),
        },
      ].slice(-15);
      setTurns(t);
      setDay(r.asof);
      input("");
      if (!initial) {
        save("history", [t, ...history].slice(0, 30));
        setTimeout(
          () =>
            document
              .getElementById("last")
              ?.scrollIntoView({ behavior: "smooth", block: "start" }),
          80,
        );
      }
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  effect(() => {
    api("catalog")
      .then((c) => {
        setCatalog(c);
        if (!c.live)
          ask("What are the record retention requirements for banks?", true);
      })
      .catch((e) => fail(e.message));
  }, []);
  function jump(d, n) {
    choose(d.family);
    L(d.prior || "");
    R(d.id);
    go(n);
  }
  const pinned = latest && saved.some((t) => t.at(-1).key === latest.key);
  const selectEntity = (val, set, all = false) => (
    <select
      aria-label="Entity"
      value={val}
      onChange={(e) => set(e.target.value)}
    >
      {all && <option value="">All entities</option>}
      {catalog.entities.map((x) => (
        <option key={x}>{x}</option>
      ))}
      {all && (
        <>
          <option>RBI archive</option>
          <option>Manual archive</option>
        </>
      )}
    </select>
  );
  const [searches, remember] = state<string[]>(read("searches"));
  function rememberSearch() {
    if (!term.trim()) return;
    const next = [term, ...searches.filter((x) => x !== term)].slice(0, 10);
    localStorage.setItem("searches", JSON.stringify(next));
    remember(next);
  }
  const results = docs.filter(
    (d) =>
      (!scope || scope === d.entity) &&
      (!cutoff || (d.published <= cutoff && d.effective <= cutoff)) &&
      [d.title, d.id, d.entity, d.action, catalog.text?.[d.id]]
        .join(" ")
        .toLowerCase()
        .includes(term.toLowerCase()),
  );
  return (
    <div className={menu ? "layout" : "layout hidden"}>
      {menu && (
        <aside inert={!!src}>
          <div className="brand">
            <Mark />
            NiyamGraph
          </div>
          <button
            className="new"
            onClick={() => {
              setTurns([]);
              input("");
              go(0);
            }}
          >
            <Plus />
            New research
          </button>
          {nav.map((label, i) => {
            const Icon = icons[i];
            return (
              <React.Fragment key={i}>
                {[0, 4, 6].includes(i) && (
                  <small>
                    {i === 0 ? "Workspace" : i === 4 ? "Library" : "System"}
                  </small>
                )}
                <button
                  className={page === i ? "active" : ""}
                  onClick={() => go(i)}
                >
                  <Icon />
                  {label}
                </button>
              </React.Fragment>
            );
          })}
          <div className="foot">
            <svg viewBox="0 0 225 100">
              {Array.from({ length: 17 }, (_, i) => (
                <path
                  key={i}
                  d={`M-10 ${20 + i * 5} Q80 ${120 - i * 6} 135 ${56 + i * 2} T250 ${i * 5}`}
                  fill="none"
                  stroke="#e8b76d"
                  opacity=".22"
                  strokeWidth=".7"
                />
              ))}
            </svg>
            <div>
              <span className="avatar">NG</span>
              <div>
                Local workspace
                <div className="sub">
                  {catalog.live ? "Gemini enabled" : "Offline mode"}
                </div>
              </div>
            </div>
          </div>
        </aside>
      )}
      <main inert={!!src}>
        <header className="bar">
          <button aria-label="Toggle navigation" onClick={() => toggle(!menu)}>
            <PanelLeft />
          </button>
          <span>Workspace</span>
          <ChevronRight />
          <b>{nav[page]}</b>
          <span className="badge">
            <Database />
            {page === 1 || page === 7 ? "Document archive" : "Fictional corpus"}
          </span>
          {page === 0 && latest && (
            <button
              className="btn"
              onClick={() =>
                save(
                  "saved",
                  pinned
                    ? saved.filter((t) => t.at(-1).key !== latest.key)
                    : [turns, ...saved],
                )
              }
            >
              <Bookmark fill={pinned ? "currentColor" : "none"} />
              {pinned ? "Saved" : "Save session"}
            </button>
          )}
        </header>
        {error && <p role="alert">{error}</p>}
        {page === 0 ? (
          <div className="workspace">
            <article>
              <div className="filters">
                <label>
                  <Landmark />
                  {selectEntity(entity, setEntity)}
                </label>
                <label>
                  <CalendarDays />
                  As of{" "}
                  <input
                    aria-label="As of"
                    type="date"
                    value={asof}
                    onChange={(e) => setDay(e.target.value)}
                  />
                </label>
                <button
                  aria-expanded={advanced}
                  onClick={() => expand(!advanced)}
                >
                  Knowledge date <ChevronDown />
                </button>
                {advanced && (
                  <>
                    <input
                      type="time"
                      aria-label="Known time"
                      value={clock}
                      onChange={(e) => time(e.target.value)}
                    />
                    <input
                      aria-label="Known by"
                      type="date"
                      value={known}
                      onChange={(e) => setKnown(e.target.value)}
                    />
                  </>
                )}
              </div>
              {!latest && !busy && (
                <>
                  <h1>New research</h1>
                  <p>
                    Ask about fictional directions or compare two dates using
                    YYYY-MM-DD.
                  </p>
                  {[
                    "Record retention",
                    "Incident reporting",
                    "Customer due diligence",
                    "Settlement logs",
                    "Instant transfers and record retention",
                  ].map((x) => (
                    <button className="btn" key={x} onClick={() => ask(x)}>
                      {x}
                      <ArrowUpRight />
                    </button>
                  ))}
                </>
              )}
              {turns.map((t) => (
                <section key={t.key} id={t === latest ? "last" : ""}>
                  <h1>{t.q}</h1>
                  <div className="meta">
                    <Clock3 />
                    {date(t.asof)} <i /> {t.entity} <i /> Known by{" "}
                    {date(t.known)} {t.clock}
                  </div>
                  <div className="answer">
                    <div className="row">
                      <span className="star">
                        <Sparkles />
                      </span>
                      <strong>Research answer</strong>
                      {t.verified && (
                        <span className="verified">
                          <ShieldCheck />
                          Source verified
                        </span>
                      )}
                    </div>
                    {!t.verified ? (
                      <div role="status">
                        <p>
                          {t.reason || "Insufficient applicable evidence"}.
                          Check the topic, entity and dates.
                        </p>
                        {t.conflicts?.map((d) => (
                          <button
                            key={d.id}
                            className="source"
                            onClick={() => open(d, d.para)}
                          >
                            <Scale />
                            {d.id} § {d.para} · {d.body}
                            <ArrowUpRight />
                          </button>
                        ))}
                      </div>
                    ) : (
                      <>
                        {t.hits.map((d, i) => (
                          <React.Fragment key={i}>
                            {t.compare &&
                              (!i ||
                                d.answer_date !==
                                  t.hits[i - 1].answer_date) && (
                                <h3>{date(d.answer_date || t.asof)}</h3>
                              )}
                            <p>
                              {d.body
                                .split(/(\d+ \w+)/)
                                .map((x, j) =>
                                  j % 2 ? <strong key={j}>{x}</strong> : x,
                                )}
                              {"\u00a0"}
                              <button
                                className="cite"
                                onClick={() => open(d, d.para)}
                              >
                                {i + 1}
                              </button>
                            </p>
                          </React.Fragment>
                        ))}
                        <div className="sourceTitle">
                          <BookOpen />
                          Sources <span>{t.hits.length}</span>
                        </div>
                        {t.hits.map((d, i) => (
                          <button
                            key={i}
                            className="source"
                            onClick={() => open(d, d.para)}
                          >
                            <span className="file">{i + 1}</span>
                            <div>
                              <b>
                                {d.title} · § {d.para}
                              </b>
                              <div className="sub">
                                {d.id} · Effective {date(d.effective)}{" "}
                                {d.recorded && " · " + d.action}
                              </div>
                            </div>
                            <ArrowUpRight />
                          </button>
                        ))}
                      </>
                    )}
                  </div>
                </section>
              ))}
              {busy && <p className="busy">Checking applicable sources…</p>}
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  ask(q);
                }}
              >
                <textarea
                  aria-label="Question"
                  maxLength={500}
                  value={q}
                  onChange={(e) => input(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      ask(q);
                    }
                  }}
                  placeholder={
                    latest
                      ? "Ask a follow-up question…"
                      : "Ask a regulatory question…"
                  }
                />
                <div className="row">
                  <span className="muted">
                    <Database /> Fictional regulations only
                  </span>
                  <button aria-label="Send" disabled={busy || !q.trim()}>
                    <ArrowUp />
                  </button>
                </div>
              </form>
            </article>
            {hit && (
              <section className="rail">
                <div className="row">
                  <GitBranch />
                  <strong>Version history</strong>
                </div>
                <p>{hit.title}</p>
                {related.map((d) => (
                  <button
                    key={d.id}
                    className={"timeline " + (d.id === hit.id ? "current" : "")}
                    onClick={() =>
                      open(
                        d,
                        catalog.events.find(
                          (e) => e.id === d.id && e.provision === hit.provision,
                        )?.para,
                      )
                    }
                  >
                    <b>
                      {date(d.effective)}{" "}
                      {d.id === hit.id && <em>Applicable</em>}
                    </b>
                    <span>
                      {d.action} · {d.id}{" "}
                      {catalog.events
                        .find((e) => e.id === d.id)
                        ?.recorded.slice(11)}
                    </span>
                  </button>
                ))}
                {related.length > 1 && (
                  <button
                    className="btn compare"
                    onClick={() =>
                      jump({ ...hit, prior: related[1]?.id || hit.prior }, 3)
                    }
                  >
                    <Columns2 />
                    Compare versions
                  </button>
                )}
                <div className="row graphTitle">
                  <Network />
                  <strong>Knowledge graph</strong>
                </div>
                <Graph
                  versions={related.slice(
                    related.findIndex((d) => d.id === hit.id),
                  )}
                  open={open}
                />
                <button className="link" onClick={() => jump(hit, 2)}>
                  Explore graph <ArrowUpRight />
                </button>
              </section>
            )}
          </div>
        ) : (
          <div className="content">
            <h1>{nav[page]}</h1>
            {page === 1 && (
              <>
                <div className="filters">
                  <label>
                    <Search />
                    <input
                      placeholder="Search text, title or ID"
                      list="search-history"
                      onBlur={rememberSearch}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") rememberSearch();
                      }}
                      value={term}
                      onChange={(e) => filter(e.target.value)}
                    />
                    <datalist id="search-history">
                      {searches.map((x) => (
                        <option key={x}>{x}</option>
                      ))}
                    </datalist>
                  </label>
                  {selectEntity(scope, setScope, true)}
                  <label>
                    Through
                    <input
                      type="date"
                      value={cutoff}
                      onChange={(e) => setCut(e.target.value)}
                    />
                  </label>
                </div>
                <p>
                  {results.length} historical documents · Includes superseded
                  versions
                </p>
              </>
            )}
            {page === 7 && (
              <>
                <p>
                  {docs.length} indexed documents · {catalog.chunks} paragraphs
                </p>
                <button
                  className="btn"
                  disabled={busy}
                  onClick={async () => {
                    wait(true);
                    try {
                      const r = await api("seed", {});
                      setCatalog(await api("catalog"));
                      notice(r.added + " added · Remaining files unchanged");
                    } catch (e) {
                      fail(e.message);
                    } finally {
                      wait(false);
                    }
                  }}
                >
                  <RefreshCw />
                  {busy ? "Indexing…" : "Refresh fictional corpus"}
                </button>{" "}
                {note}
              </>
            )}
            {[1, 7].includes(page) &&
              (page === 7 ? docs : results).slice(0, batch).map((d) => (
                <button className="source" key={d.id} onClick={() => open(d)}>
                  <FileText />
                  <div>
                    {d.title} · {d.entity}
                    <div className="sub">
                      {d.id} · {d.action} · {date(d.effective)} ·{" "}
                      {d.format.toUpperCase()}
                    </div>
                  </div>
                  {page === 7 ? "Indexed" : <ChevronRight />}
                </button>
              ))}
            {[1, 7].includes(page) &&
              (page === 7 ? docs : results).length > batch && (
                <button className="btn more" onClick={() => more(batch + 24)}>
                  Show more documents
                </button>
              )}
            {[2, 3].includes(page) && a && (
              <>
                <select
                  aria-label="Direction"
                  value={family}
                  onChange={(e) => {
                    choose(e.target.value);
                    L("");
                    R("");
                  }}
                >
                  {docs
                    .filter((d) => !d.prior && d.source === "fictional")
                    .map((d) => (
                      <option value={d.family} key={d.id}>
                        {d.entity} · {d.title}
                      </option>
                    ))}
                </select>
                {page === 2 ? (
                  <Lineage
                    key={family}
                    catalog={catalog}
                    versions={versions}
                    open={open}
                    date={date}
                  />
                ) : (
                  <>
                    <div className="diff">
                      {[a, b].map((d, i) => (
                        <select
                          key={i}
                          aria-label={i ? "Later" : "Earlier"}
                          value={d.id}
                          onChange={(e) => (i ? R : L)(e.target.value)}
                        >
                          {versions.map((v) => (
                            <option key={v.id} value={v.id}>
                              {v.id} · {date(v.effective)} · {v.action}
                            </option>
                          ))}
                        </select>
                      ))}
                    </div>
                    <Diff a={a} b={b} open={open} />
                  </>
                )}
              </>
            )}
            {[4, 5].includes(page) &&
              (page === 4 ? history : saved)
                .map((t) => (
                  <button
                    key={t.at(-1).key}
                    className="source"
                    onClick={() => resume(t)}
                  >
                    <MessagesSquare />
                    <div>
                      {t.at(-1).q}
                      <div className="sub">
                        {t.at(-1).entity} · {date(t.at(-1).asof)} · {t.length}{" "}
                        {t.length === 1 ? "turn" : "turns"}
                      </div>
                    </div>
                    <ChevronRight />
                  </button>
                ))
                .concat([])}
            {((page === 4 && !history.length) ||
              (page === 5 && !saved.length)) && <p>No sessions here yet.</p>}
            {page === 6 &&
              (metrics ? (
                <>
                  <p>
                    Offline evaluation · {metrics.cases.length} cases ·{" "}
                    {suite === "challenge"
                      ? "First result per document"
                      : "First result per question"}
                  </p>
                  <div className="tabs">
                    {["challenge", "regression"].map((x) => (
                      <button
                        aria-pressed={suite === x}
                        key={x}
                        onClick={() => switchSuite(x)}
                      >
                        {x === "challenge" ? "Challenge set" : "Regression set"}
                      </button>
                    ))}
                  </div>
                  <div className="metrics">
                    {Object.entries(metrics.metrics).map(([k, v]) => (
                      <div className="paper" key={k}>
                        {k}
                        <h2>{String(v)}</h2>
                      </div>
                    ))}
                  </div>
                  {metrics.cases.map((c, i) => (
                    <p className="result" key={i}>
                      <em className={c.passed ? "" : "miss"}>
                        {c.passed ? "Pass" : "Miss"}
                      </em>{" "}
                      {c.day} · {c.q}{" "}
                      {c.category && (
                        <span className="sub">
                          {c.category} · Expected{" "}
                          {c.expected.join(", ") || "abstention"} · Observed{" "}
                          {c.observed.join(", ") || "abstention"}
                        </span>
                      )}
                    </p>
                  ))}
                </>
              ) : (
                "Running evaluation…"
              ))}
          </div>
        )}
      </main>
      {src && <Source {...src} close={() => show(null)} />}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);

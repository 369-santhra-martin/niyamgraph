import React, { useState } from "react";
import {
  ArrowUpRight,
  Bookmark,
  Search,
  MessagesSquare,
  Clock3,
  FileText,
} from "lucide-react";

// Longest common subsequence keeps unchanged words aligned after insertions.
function delta(body, other, removed) {
  const a = body.split(/\s+/),
    b = other.split(/\s+/);
  const lengths = Array.from({ length: a.length + 1 }, () =>
    Array(b.length + 1).fill(0),
  );
  for (let i = a.length - 1; i >= 0; i--)
    for (let j = b.length - 1; j >= 0; j--)
      lengths[i][j] =
        a[i] === b[j]
          ? 1 + lengths[i + 1][j + 1]
          : Math.max(lengths[i + 1][j], lengths[i][j + 1]);
  let i = 0,
    j = 0;
  const same = new Set();
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) {
      same.add(i++);
      j++;
    } else if (lengths[i + 1][j] >= lengths[i][j + 1]) i++;
    else j++;
  }
  return a.map((word, k) =>
    same.has(k) ? (
      word + " "
    ) : (
      <mark key={k}>{removed ? <del>{word}</del> : <ins>{word}</ins>} </mark>
    ),
  );
}
function snapshot(d, catalog) {
  const events = catalog.events.filter((e) => e.family === d.family);
  if (!events.length)
    return d.action === "Withdrawn"
      ? []
      : catalog.parts
          .filter((p) => p.id === d.id)
          .map((p) => ({ ...d, ...p, provision: p.para }));
  const seq = events.find((e) => e.id === d.id).seq;
  const current = new Map<string, any>();
  for (const e of events
    .filter((e) => e.seq <= seq)
    .sort((a, b) => a.seq - b.seq)) {
    if (e.action === "Withdrawn") current.delete(e.provision);
    else current.set(e.provision, e);
  }
  return [...current.values()];
}
export function Diff({ a, b, open, catalog, date }) {
  const sides = [snapshot(a, catalog), snapshot(b, catalog)];
  const ids = [...new Set(sides.flat().map((x) => x.provision))];
  const changes = ids.map((id) => {
    const [l, r] = sides.map((rows) => rows.find((x) => x.provision === id));
    return {
      l,
      r,
      status: !l
        ? "Added"
        : !r
          ? "Deleted"
          : l.body !== r.body
            ? "Modified"
            : l.para !== r.para
              ? "Renumbered"
              : "Unchanged",
    };
  });
  const [only, toggle] = useState(false);
  const rows = changes.filter((x) => !only || x.status !== "Unchanged");
  return (
    <div className="compareBody">
      <div className="changeSummary">
        {["Added", "Deleted", "Modified", "Renumbered", "Unchanged"].map(
          (x) => (
            <span key={x} className={x}>
              {x} · {changes.filter((c) => c.status === x).length}
            </span>
          ),
        )}
        <label>
          <input
            type="checkbox"
            checked={only}
            onChange={(e) => toggle(e.target.checked)}
          />
          Changes only
        </label>
      </div>
      <div className="pair">
        {[a, b].map((d, i) => (
          <button className="version" key={i} onClick={() => open(d)}>
            <small>
              {i ? "To" : "From"} · {d.id}
            </small>
            <b>{date(d.effective)}</b>
            <ArrowUpRight />
          </button>
        ))}
      </div>
      {!rows.length && <p role="status">No matching provision changes.</p>}
      {rows.map(({ l, r, status }, idx) => (
        <div className="pair" key={idx}>
          {[l, r].map((p, i) => (
            <div key={i} className={"change " + (i ? "after" : "before")}>
              <small className={status}>
                {status}
                {p && " · § " + p.para}
              </small>
              {p ? (
                <>
                  <p>{delta(p.body, (i ? l : r)?.body || "", !i)}</p>
                  <button onClick={() => open(p, p.para)}>
                    <FileText />
                    {p.id} · § {p.para}
                    <ArrowUpRight />
                  </button>
                </>
              ) : (
                <p className="muted">Provision absent in this version</p>
              )}
            </div>
          ))}
        </div>
      ))}
      <p className="muted">
        Changes follow the selected release order. Each source link opens the
        instrument that supplied the paragraph.
      </p>
    </div>
  );
}
export function Sessions({ items, resume, saved, save, date }) {
  const [query, filter] = useState(""),
    [sort, order] = useState("Recent first");
  const list = items.filter((t) =>
    t.some((v) =>
      [v.q, v.entity, v.asof, ...v.hits.map((h) => h.id)]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase()),
    ),
  );
  if (sort === "Oldest first") list.reverse();
  return (
    <section className="sessions">
      <div className="filters">
        <label>
          <Search />
          <input
            aria-label="Search sessions"
            type="search"
            placeholder="Search questions, dates or sources"
            value={query}
            onChange={(e) => filter(e.target.value)}
          />
        </label>
        <select
          aria-label="Sort sessions"
          value={sort}
          onChange={(e) => order(e.target.value)}
        >
          <option>Recent first</option>
          <option>Oldest first</option>
        </select>
      </div>
      <p className="muted" role="status">
        {list.length} {list.length === 1 ? "session" : "sessions"} · Stored in
        this browser
      </p>
      {!list.length && (
        <div className="empty">
          <MessagesSquare />
          <h2>{query ? "No matches" : "Your research will appear here"}</h2>
          <p>
            {query
              ? "Try another phrase or source ID."
              : "Ask a question or save a conversation in Research."}
          </p>
        </div>
      )}
      {list.map((t) => {
        const v = t.at(-1),
          pinned = saved.some((s) => s.at(-1).key === v.key);
        return (
          <div className="session" key={v.key}>
            <button className="source" onClick={() => resume(t)}>
              <div>
                <small>
                  {v.entity} · {date(v.asof)}
                </small>
                <h3>{v.q}</h3>
                <p>{v.hits[0]?.body || "No verified answer"}</p>
                <span className="muted">
                  <Clock3 />
                  {new Date(v.key).toLocaleDateString()} · {t.length}{" "}
                  {t.length === 1 ? "turn" : "turns"} · {v.hits.length}{" "}
                  citations
                </span>
              </div>
              <ArrowUpRight />
            </button>
            <button
              className="pin"
              aria-label={pinned ? "Remove bookmark" : "Bookmark session"}
              aria-pressed={pinned}
              onClick={() =>
                save(
                  "saved",
                  pinned
                    ? saved.filter((s) => s.at(-1).key !== v.key)
                    : [t, ...saved],
                )
              }
            >
              <Bookmark fill={pinned ? "currentColor" : "none"} />
            </button>
          </div>
        );
      })}
    </section>
  );
}

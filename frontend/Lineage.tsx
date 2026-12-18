import React, { useState } from "react";
import {
  FileText,
  ArrowUpRight,
  Minus,
  Plus,
  GitBranch,
  Search,
} from "lucide-react";

export function Lineage({ catalog, versions, open, date }) {
  const [zoom, scale] = useState(100),
    [term, filter] = useState(""),
    [kind, change] = useState("All relationships"),
    [focus, highlight] = useState(""),
    [cut, setCut] = useState("");
  const events = catalog.events || [];
  const parts = (doc) =>
    catalog.parts
      .filter((p) => p.id === doc.id)
      .map((p) => ({
        ...doc,
        ...p,
        ...events.find((e) => e.id === doc.id && e.para === p.para),
      }));
  const eligible = (d) => !cut || (d.known <= cut && d.effective <= cut);
  const ordered = versions
    .filter(eligible)
    .flatMap(parts)
    .sort((a, b) =>
      (b.recorded || b.known).localeCompare(a.recorded || a.known),
    );
  const provision = (p) => p.provision || p.para;
  function links(p) {
    const list = [];
    const older = ordered
      .slice(ordered.indexOf(p) + 1)
      .find((x) => provision(x) === provision(p));
    if (older)
      list.push([
        p.action === "Withdrawn"
          ? "Withdraws"
          : p.action === "Renumbered"
            ? "Renumbers"
            : p.action === "Corrected"
              ? "Corrects"
              : "Supersedes",
        older,
      ]);
    if (p.action === "Withdrawn" && !p.provision && p.prior) {
      const prior = ordered.filter(
        (x) => x.id === p.prior && x.para !== older?.para,
      );
      prior.forEach((x) => list.push(["Withdraws", x]));
    }
    for (const [key, label] of [
      ["dependency", "Depends on"],
      ["reference", "References"],
      ["conflict", "Conflicts with"],
    ]) {
      const target = events.find(
        (x) =>
          x.provision === p[key] &&
          x.recorded <= p.recorded &&
          x.effective <= p.effective,
      );
      if (target) list.push([label, target]);
      if (p.provision)
        events
          .filter(
            (x) =>
              x[key] === p.provision &&
              eligible(x) &&
              x.recorded >= p.recorded &&
              events.find(
                (v) =>
                  v.provision === p.provision &&
                  v.recorded <= x.recorded &&
                  v.effective <= x.effective,
              )?.id === p.id,
          )
          .forEach((x) =>
            list.push([
              key === "conflict"
                ? label
                : key === "dependency"
                  ? "Required by"
                  : "Referenced by",
              x,
            ]),
          );
    }
    return list;
  }
  const nodes = ordered.map((p) => ({ p, edges: links(p) }));
  const options = Array.from(
    new Set<string>(nodes.flatMap((n) => n.edges.map((e) => e[0]))),
  );
  const visible = nodes.filter(
    ({ p, edges }) =>
      (kind === "All relationships" || edges.some((e) => e[0] === kind)) &&
      [p.id, p.action, p.para, p.body, ...edges.map((e) => e[1].id)]
        .join(" ")
        .toLowerCase()
        .includes(term.toLowerCase()),
  );
  return (
    <section className="lineage">
      <div className="filters">
        <label>
          <Search />
          <input
            aria-label="Filter nodes"
            placeholder="Find a provision"
            value={term}
            onChange={(e) => filter(e.target.value)}
          />
        </label>
        <select
          aria-label="Relationship"
          value={kind}
          onChange={(e) => change(e.target.value)}
        >
          {["All relationships", ...options].map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <label>
          Through{" "}
          <input
            type="date"
            value={cut}
            onChange={(e) => {
              setCut(e.target.value);
              change("All relationships");
            }}
          />
        </label>
        <div className="row zoom">
          <button
            aria-label="Zoom out"
            disabled={zoom <= 75}
            onClick={() => scale(zoom - 25)}
          >
            <Minus />
          </button>
          <button aria-label="Reset zoom" onClick={() => scale(100)}>
            {zoom}%
          </button>
          <button
            aria-label="Zoom in"
            disabled={zoom >= 175}
            onClick={() => scale(zoom + 25)}
          >
            <Plus />
          </button>
        </div>
      </div>
      <div className="key">
        <span>{visible.length} provisions</span>
        <span>Historical links at issue</span>
        <span>Focus a node to trace its connections</span>
      </div>
      <div
        className="canvas"
        tabIndex={0}
        role="region"
        aria-label="Provision lineage"
        style={{ fontSize: zoom * 0.14 + "px" }}
      >
        {!visible.length && <p>No provisions match these filters.</p>}
        {visible.map(({ p, edges }) => {
          const id = p.id + p.para;
          return (
            <div
              key={id}
              className={
                "branch " +
                (focus === id ||
                edges.some((e) => e[1].id + e[1].para === focus)
                  ? "lit"
                  : "")
              }
            >
              <button
                className="docnode"
                onClick={() => open(p, p.para)}
                onFocus={() => highlight(id)}
                onMouseEnter={() => highlight(id)}
              >
                <small>
                  <FileText /> {p.id} · § {p.para}
                </small>
                <b>
                  {p.action} · {date(p.effective)}
                </b>
                <span>{p.body}</span>
                <span className="sub">
                  Known {date(p.known)} {p.recorded?.slice(11)}
                </span>
              </button>
              <div className="edges">
                {edges
                  .filter((e) => kind === "All relationships" || e[0] === kind)
                  .map(([label, x]) => (
                    <div
                      key={label + x.id + x.para}
                      className={
                        "edge " +
                        (label.startsWith("Conflict") ? "warning" : "")
                      }
                    >
                      <span>{label}</span>
                      <button
                        onFocus={() => highlight(x.id + x.para)}
                        onMouseEnter={() => highlight(x.id + x.para)}
                        onClick={() => open(x, x.para)}
                      >
                        {x.id} · § {x.para}
                        <ArrowUpRight />
                      </button>
                    </div>
                  ))}
                {!edges.length && (
                  <span className="muted">
                    <GitBranch /> Original provision
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}

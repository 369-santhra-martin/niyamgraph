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
  const selected =
    visible.find((n) => n.p.id + n.p.para === focus) ||
    visible.find((n) => n.edges.some((e) => e[0] === "Conflicts with")) ||
    visible[0];
  const edges =
    selected?.edges.filter(
      (e) => kind === "All relationships" || kind === e[0],
    ) || [];
  const anchor = selected?.p;
  const [hover, point] = useState(-1);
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
      <div className="atlas">
        <div className="nodeList">
          <div className="listHead">
            <GitBranch /> Provisions <b>{visible.length}</b>
          </div>
          <div className="choices" aria-label="Choose a provision" role="group">
            {visible.map(({ p, edges }, i) => (
              <button
                key={p.id + p.para}
                aria-pressed={anchor === p}
                onClick={() => highlight(p.id + p.para)}
                onKeyDown={(e) => {
                  if (["ArrowDown", "ArrowUp"].includes(e.key)) {
                    e.preventDefault();
                    const j =
                      (i + (e.key === "ArrowDown" ? 1 : -1) + visible.length) %
                      visible.length;
                    const x = visible[j].p;
                    highlight(x.id + x.para);
                    (
                      e.currentTarget.parentElement.children[j] as HTMLElement
                    ).focus();
                  }
                }}
              >
                <span>
                  {p.id} · § {p.para}
                </span>
                <small>
                  {p.action} · {date(p.effective)}
                </small>
                <b>{edges.length}</b>
              </button>
            ))}
          </div>
        </div>
        {!anchor ? (
          <p role="status">No provisions match these filters.</p>
        ) : (
          <div className="graphPanel">
            <div className="maphead">
              <span>Relationship explorer</span>
              <span aria-live="polite">
                {anchor.id} · § {anchor.para} · {edges.length} links
              </span>
            </div>
            <div
              className="viewport"
              tabIndex={0}
              role="region"
              aria-label="Provision lineage"
            >
              <div
                className="network"
                style={{
                  fontSize: zoom * 0.14 + "px",
                  height: Math.max(30, edges.length * 7.4) + "em",
                }}
              >
                <svg
                  className="routes"
                  viewBox="0 0 1000 600"
                  preserveAspectRatio="none"
                  aria-hidden="true"
                >
                  {edges.map(([label], i) => {
                    const y = (600 * (i + 0.5)) / edges.length;
                    return (
                      <path
                        key={i}
                        className={hover === i ? "traced" : ""}
                        d={`M 337 300 C 426 300 414 ${y} 487 ${y} H 650`}
                        fill="none"
                        stroke={
                          label.startsWith("Conflict")
                            ? "#f6a68b"
                            : label.includes("Depend")
                              ? "#8dd7c4"
                              : "#e8b76d"
                        }
                        strokeWidth="1.7"
                        vectorEffect="non-scaling-stroke"
                      />
                    );
                  })}
                </svg>
                <button
                  className="docnode hub"
                  onClick={() => open(anchor, anchor.para)}
                >
                  <small>
                    <FileText /> {anchor.id} · § {anchor.para}
                  </small>
                  <b>{anchor.title}</b>
                  <span>{anchor.body}</span>
                  <span className="hubLink">
                    Open paragraph <ArrowUpRight />
                  </span>
                </button>
                {edges.map(([label, x], i) => (
                  <div
                    key={label + x.id + x.para}
                    style={{ top: (100 * (i + 0.5)) / edges.length + "%" }}
                    className={
                      "satellite " +
                      (label.startsWith("Conflict") ? "warning" : "")
                    }
                    onMouseEnter={() => point(i)}
                    onMouseLeave={() => point(-1)}
                  >
                    <span>{label}</span>
                    <button
                      onFocus={() => point(i)}
                      onBlur={() => point(-1)}
                      onClick={() => open(x, x.para)}
                    >
                      <b>
                        {x.id} · § {x.para}
                      </b>
                      <small>
                        {date(x.effective)} · {x.action}
                      </small>
                      <ArrowUpRight />
                    </button>
                  </div>
                ))}
                {!edges.length && (
                  <p className="origin">
                    Original provision
                    <br />
                    No earlier links in this view.
                  </p>
                )}
              </div>
            </div>
            <div className="mapfoot">
              <span>Effective {date(anchor.effective)}</span>
              <span>
                Known {date(anchor.known)} {anchor.recorded?.slice(11)}
              </span>
            </div>
          </div>
        )}
      </div>
      <p className="muted">
        Links describe the historical instruments. Use ↑ and ↓ to trace
        versions, then open a node for its exact source.
      </p>
    </section>
  );
}

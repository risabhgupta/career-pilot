(function () {
  "use strict";
  var TZ = "UTC";
  var VIEWS = ["overview", "upcoming", "applications", "insights", "actions", "digest"];
  var STATUS = [
    ["offer", "Offer"], ["interview", "Interview / screen"], ["assessment", "Assessment"], ["acknowledged", "Acknowledged"],
    ["submitted", "Submitted, awaiting"], ["rejected", "Rejected"], ["closed", "Closed"]
  ];
  var SLABEL = {}; STATUS.forEach(function (s) { SLABEL[s[0]] = s[1]; });
  var root = document.getElementById("view");
  var D = null, ROWS = [], TODAY = "";
  var appState = { q: "", status: "", country: "", source: "", day: "", sort: "applied", dir: -1, shown: 50 };

  // ---------- helpers
  function h(tag, attrs) {
    var el = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      var v = attrs[k];
      if (v == null || v === false) return;
      if (k === "class") el.className = v;
      else if (k === "text") el.textContent = v;
      else if (k === "style") el.setAttribute("style", v);
      else if (k.indexOf("on") === 0) el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? "" : v);
    });
    for (var i = 2; i < arguments.length; i++) add(el, arguments[i]);
    return el;
  }
  function add(el, c) {
    if (c == null || c === false) return;
    if (Array.isArray(c)) c.forEach(function (x) { add(el, x); });
    else el.appendChild(typeof c === "object" ? c : document.createTextNode(String(c)));
  }
  function tzShort() { return D.tz_short || TZ; }
  function tzDate(d) {
    return new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" }).format(d);
  }
  function dayLabel(iso, long) {
    var p = iso.split("-"); var d = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2], 12));
    return new Intl.DateTimeFormat("en-GB", { timeZone: "UTC", weekday: long ? "long" : "short", day: "numeric", month: "short", year: long ? "numeric" : undefined }).format(d);
  }
  function timeLabel(d) {
    return new Intl.DateTimeFormat("en-GB", { timeZone: TZ, hour: "numeric", minute: "2-digit", hour12: true }).format(d).toUpperCase();
  }
  function addDays(iso, n) {
    var p = iso.split("-"); var d = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2], 12)); d.setUTCDate(d.getUTCDate() + n);
    return d.toISOString().slice(0, 10);
  }
  function daysBetween(a, b) { return Math.round((Date.parse(b + "T12:00:00Z") - Date.parse(a + "T12:00:00Z")) / 864e5); }
  function pct(n, d) { return d ? (Math.round(n * 1000 / d) / 10).toFixed(1) + "%" : "0%"; }
  function count(arr, fn) { var m = {}; arr.forEach(function (r) { var k = fn(r); m[k] = (m[k] || 0) + 1; }); return m; }
  function chip(cls, text) { return h("span", { class: "chip s-" + cls, text: text }); }
  function isReply(r) { return r.status === "offer" || r.status === "rejected" || r.status === "closed" || r.status === "interview" || r.status === "assessment"; }
  function coKey(n) { return String(n || "").replace(/\([^)]*\)/g, " ").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim(); }
  function pageHead(title, sub) { return h("div", { class: "view-head" }, h("p", { class: "eyebrow", text: "Job search" }), h("h1", { text: title }), sub ? h("p", { text: sub }) : null); }

  function eventInfo(ev) {
    var s = new Date(ev.start), e = new Date(ev.end);
    var day = tzDate(s), when;
    if (ev.deadline) when = "Due " + timeLabel(s);
    else if (ev.approx) when = "about " + timeLabel(s);
    else if (ev.end !== ev.start) when = timeLabel(s) + " – " + timeLabel(e);
    else when = timeLabel(s);
    return { day: day, when: when, start: s, end: e };
  }
  function relative(ev) {
    var now = Date.now(), s = +new Date(ev.start), e = +new Date(ev.end);
    if (now > Math.max(s, e) + 60000) return "past";
    if (now >= s && now <= e) return "happening now";
    var mins = Math.round((s - now) / 60000);
    if (mins < 60) return "in " + mins + " min";
    var hrs = Math.round(mins / 60);
    if (hrs < 36) return "in " + hrs + " h";
    return "in " + Math.round(hrs / 24) + " days";
  }

  // ---------- charts (plain SVG/CSS, no libraries)
  function hbars(items, opt) {
    opt = opt || {};
    var max = Math.max.apply(null, items.map(function (i) { return i.value; }).concat([1]));
    return h("div", { class: "hb" }, items.map(function (i) {
      return h("div", { class: "hb-row" },
        h("span", { class: "lbl", title: i.label, text: i.label }),
        h("span", { class: "hb-bar" }, h("i", { style: "width:" + Math.max(1.5, i.value * 100 / max) + "%" + (i.color ? ";background:" + i.color : "") })),
        h("span", { class: "val", text: i.text || String(i.value) }));
    }));
  }
  function columns(items, opt) {
    opt = opt || {};
    var W = 520, H = 200, padL = 28, padB = 30, padT = 10;
    var max = Math.max.apply(null, items.map(function (i) { return i.value; }).concat([1]));
    var step = max <= 5 ? 1 : max <= 20 ? 5 : max <= 60 ? 10 : 20;
    var top = Math.ceil(max / step) * step;
    var n = items.length, bw = (W - padL - 6) / n;
    var NS = "http://www.w3.org/2000/svg";
    function s(tag, a) { var el = document.createElementNS(NS, tag); Object.keys(a || {}).forEach(function (k) { el.setAttribute(k, a[k]); }); return el; }
    var svg = s("svg", { viewBox: "0 0 " + W + " " + H, class: "cols", role: "img", "aria-label": opt.label || "chart" });
    for (var g = 0; g <= top; g += step) {
      var y = padT + (H - padT - padB) * (1 - g / top);
      svg.appendChild(s("line", { x1: padL, x2: W, y1: y, y2: y, class: "grid" }));
      var t = s("text", { x: padL - 4, y: y + 3, "text-anchor": "end" }); t.textContent = g; svg.appendChild(t);
    }
    items.forEach(function (it, i) {
      var bh = (H - padT - padB) * it.value / top, x = padL + i * bw + bw * 0.14, w = bw * 0.72;
      var r = s("rect", { x: x, y: H - padB - bh, width: w, height: Math.max(bh, it.value ? 1 : 0), rx: 2, class: "bar" + (opt.cls ? " " + opt.cls : "") });
      var tt = s("title"); tt.textContent = it.label + ": " + it.value; r.appendChild(tt); svg.appendChild(r);
      if (it.value && bw > 22) { var v = s("text", { x: x + w / 2, y: H - padB - bh - 3, "text-anchor": "middle" }); v.textContent = it.value; svg.appendChild(v); }
      if (n <= 10 || i % Math.ceil(n / 8) === 0 || i === n - 1) {
        var l = s("text", { x: x + w / 2, y: H - 12, "text-anchor": "middle" }); l.textContent = it.short || it.label; svg.appendChild(l);
      }
    });
    return svg;
  }

  // ---------- derived numbers
  function kpis() {
    var c = count(ROWS, function (r) { return r.status; });
    var total = ROWS.length;
    var replies = ROWS.filter(isReply).length;
    var mature = ROWS.filter(function (r) { return daysBetween(r.applied, TODAY) > 14; });
    var matureReplies = mature.filter(isReply).length;
    var wk = addDays(TODAY, -6);
    return {
      total: total, c: c, replies: replies,
      today: ROWS.filter(function (r) { return r.applied === TODAY; }).length,
      week: ROWS.filter(function (r) { return r.applied >= wk && r.applied <= TODAY; }).length,
      rejected: (c.rejected || 0) + (c.closed || 0), assess: c.assessment || 0, inter: c.interview || 0,
      ack: (c.acknowledged || 0), awaiting: (c.submitted || 0) + (c.acknowledged || 0),
      rate: pct(replies, total), matureRate: pct(matureReplies, mature.length), matureN: mature.length, matureReplies: matureReplies
    };
  }
  function futureEvents() {
    var now = Date.now();
    return D.upcoming.filter(function (e) { return +new Date(e.end) + 60000 >= now; }).sort(function (a, b) { return new Date(a.start) - new Date(b.start); });
  }
  function pastEvents() {
    var now = Date.now();
    return D.upcoming.filter(function (e) { return +new Date(e.end) + 60000 < now; }).sort(function (a, b) { return new Date(b.start) - new Date(a.start); });
  }

  // ---------- views
  function eventItem(ev, compact) {
    var i = eventInfo(ev), rel = relative(ev);
    return h("li", { class: "item" + (i.day === TODAY ? " today" : "") },
      h("div", { class: "row" },
        h("span", { class: "when", text: dayLabel(i.day) + ", " + i.when + " " + tzShort() }),
        h("span", null, chip(ev.type === "assessment" ? "assessment" : "interview", ev.type === "assessment" ? (ev.deadline ? "Assessment due" : "Assessment") : "Interview"), " ", h("span", { class: "muted fine", text: rel }))),
      h("h3", { text: ev.title }), ev.note && !compact ? h("p", { text: ev.note }) : null);
  }

  function viewOverview() {
    var k = kpis();
    var f = h("div", null, pageHead("Overview", "Where every application stands. Last updated " + D.generated_label + ". Times are " + D.tz_label + "."));
    var grid = h("div", { class: "kpis" },
      kpi("Total submitted", k.total, "unique roles", true),
      kpi("Applied today", k.today, dayLabel(TODAY)),
      kpi("Applied this week", k.week, "last 7 days"),
      kpi("Rejected / closed", k.rejected, pct(k.rejected, k.total) + " of submitted"),
      kpi("Assessments", k.assess, "in progress or invited"),
      kpi("Interviews / screens", k.inter, "booked or pending"),
      kpi("Response rate", k.rate, k.replies + " replies; auto-acks excluded", true),
      kpi("Rate, apps older than 14 d", k.matureRate, k.matureReplies + " of " + k.matureN),
      kpi("Awaiting a reply", k.awaiting, k.ack + " acknowledged"));
    f.appendChild(h("section", null, grid));
    var segs = STATUS.map(function (s) { return [s[0], s[1], k.c[s[0]] || 0]; });
    f.appendChild(h("section", { class: "panel hero-panel" }, h("h2", { text: "Status mix" }),
      h("div", { class: "stack", role: "img", "aria-label": "Status mix" }, segs.map(function (s) { return h("i", { class: "s-" + s[0], style: "width:" + (s[2] * 100 / k.total) + "%", title: s[1] + ": " + s[2] }); })),
      h("ul", { class: "legend" }, segs.map(function (s) { return h("li", { class: "s-" + s[0], text: s[1] + " " + s[2] }); }))));
    var up = futureEvents().slice(0, 3);
    var act = D.actions.filter(function (a) { return a.priority === "high"; }).slice(0, 3);
    f.appendChild(h("div", { class: "grid2" },
      h("section", { class: "panel" }, h("h2", { text: "Next up" }),
        up.length ? h("ul", { class: "list" }, up.map(function (e) { return eventItem(e, true); })) : h("p", { class: "muted", text: "Nothing scheduled." }),
        h("p", null, h("a", { href: "#/upcoming", text: "All upcoming →" }))),
      h("section", { class: "panel" }, h("h2", { text: "Needs you" }),
        act.length ? h("ul", { class: "list" }, act.map(function (a) { return h("li", { class: "item " + a.priority }, h("h3", { text: a.title })); })) : h("p", { class: "muted", text: "Nothing urgent." }),
        h("p", null, h("a", { href: "#/actions", text: D.actions.length + (D.actions.length === 1 ? " open item →" : " open items →") })))));
    f.appendChild(h("p", { class: "muted fine" }, "Response rate = (rejected + closed + interviews + assessments) ÷ all submitted. Automatic acknowledgement emails do not count as replies. Offers: " + (k.c.offer || 0) + "."));
    return f;
  }
  function kpi(label, value, sub, accent) {
    return h("div", { class: "kpi" + (accent ? " accent" : "") }, h("span", { text: label }), h("b", { text: String(value) }), sub ? h("small", { text: sub }) : null);
  }

  function viewUpcoming() {
    var f = h("div", null, pageHead("Upcoming", "Interviews and assessments, in " + D.tz_label + "."));
    var ev = futureEvents();
    if (!ev.length) f.appendChild(h("p", { class: "muted", text: "Nothing scheduled right now." }));
    var cur = "";
    var list = null;
    ev.forEach(function (e) {
      var i = eventInfo(e);
      if (i.day !== cur) {
        cur = i.day;
        f.appendChild(h("h2", { class: "day-h", text: (i.day === TODAY ? "Today · " : i.day === addDays(TODAY, 1) ? "Tomorrow · " : "") + dayLabel(i.day, true) }));
        list = h("ul", { class: "list" }); f.appendChild(list);
      }
      list.appendChild(eventItem(e));
    });
    var past = pastEvents();
    if (past.length) {
      f.appendChild(h("h2", { class: "day-h", text: "Recently held" }));
      f.appendChild(h("ul", { class: "list" }, past.slice(0, 8).map(function (e) { return eventItem(e); })));
    }
    f.appendChild(h("p", { class: "muted fine", text: "Dates come from the tracker and calendar invites. A time marked “about” is a target, not a booked slot." }));
    return f;
  }

  function matches(r) {
    var s = appState;
    if (s.status && r.status !== s.status) return false;
    if (s.country && r.country !== s.country) return false;
    if (s.source && r.source !== s.source) return false;
    if (s.day && r.applied !== s.day) return false;
    if (s.q) {
      var hay = (r.company + " " + r.role + " " + r.location + " " + r.country + " " + r.source + " " + r.status_label).toLowerCase();
      var parts = s.q.toLowerCase().split(/\s+/).filter(Boolean);
      for (var i = 0; i < parts.length; i++) if (hay.indexOf(parts[i]) === -1) return false;
    }
    return true;
  }
  function viewApplications() {
    var f = h("div", null, pageHead("Applications", "Search, filter and sort every submitted application."));
    function opts(vals, all) { return [h("option", { value: "", text: all })].concat(vals.map(function (v) { return h("option", { value: v[0], text: v[1] }); })); }
    var countries = Object.keys(count(ROWS, function (r) { return r.country; })).sort();
    var sources = Object.keys(count(ROWS, function (r) { return r.source; })).sort();
    var days = Object.keys(count(ROWS, function (r) { return r.applied; })).sort().reverse();
    var q = h("input", { type: "search", placeholder: "Company, role, city…", value: appState.q, autocomplete: "off", "aria-label": "Search" });
    function sel(key, label, options) {
      var s = h("select", { "aria-label": label, onchange: function () { appState[key] = s.value; appState.shown = 50; draw(); } }, options);
      s.value = appState[key]; return h("label", null, label, s);
    }
    f.appendChild(h("div", { class: "filters" },
      h("label", { class: "wide" }, "Search", q),
      sel("status", "Status", opts(STATUS, "All statuses")),
      sel("country", "Country", opts(countries.map(function (c) { return [c, c]; }), "All countries")),
      sel("source", "Source", opts(sources.map(function (c) { return [c, c]; }), "All sources")),
      sel("day", "Applied on", opts(days.map(function (d) { return [d, dayLabel(d)]; }), "Any day"))));
    var info = h("p", { class: "count", "aria-live": "polite" });
    var wrap = h("div", { class: "tbl-wrap" });
    f.appendChild(info); f.appendChild(wrap);
    q.addEventListener("input", function () { appState.q = q.value; appState.shown = 50; draw(); });
    var cols = [["company", "Company"], ["role", "Role"], ["location", "Location"], ["country", "Country"], ["source", "Source"], ["applied", "Applied"], ["status", "Status"]];
    function draw() {
      var list = ROWS.filter(matches);
      var key = appState.sort, dir = appState.dir;
      list.sort(function (a, b) {
        var x = key === "status" ? STATUS.map(function (s) { return s[0]; }).indexOf(a.status) : String(a[key] || "").toLowerCase();
        var y = key === "status" ? STATUS.map(function (s) { return s[0]; }).indexOf(b.status) : String(b[key] || "").toLowerCase();
        if (x < y) return -dir; if (x > y) return dir;
        return b.n - a.n;
      });
      info.textContent = "Showing " + Math.min(appState.shown, list.length) + " of " + list.length + " matching (" + ROWS.length + " total)";
      var head = h("tr", null, cols.map(function (c) {
        var on = appState.sort === c[0];
        return h("th", { scope: "col", "aria-sort": on ? (appState.dir > 0 ? "ascending" : "descending") : "none" },
          h("button", { type: "button", onclick: function () { if (appState.sort === c[0]) appState.dir = -appState.dir; else { appState.sort = c[0]; appState.dir = c[0] === "applied" ? -1 : 1; } draw(); } },
            c[1], on ? (appState.dir > 0 ? " ▲" : " ▼") : ""));
      }));
      var body = list.slice(0, appState.shown).map(function (r) {
        return h("tr", null,
          h("td", { class: "co", "data-label": "Company", text: r.company }),
          h("td", { "data-label": "Role", text: r.role }),
          h("td", { "data-label": "Location", text: r.location || "—" }),
          h("td", { "data-label": "Country", text: r.country }),
          h("td", { "data-label": "Source", text: r.source }),
          h("td", { "data-label": "Applied", text: dayLabel(r.applied) }),
          h("td", { "data-label": "Status" }, chip(r.status, r.status_label || SLABEL[r.status])));
      });
      wrap.replaceChildren(h("table", { class: "dt" }, h("thead", null, head), h("tbody", null, body.length ? body : h("tr", null, h("td", { colspan: 7, text: "No applications match." })))));
      if (list.length > appState.shown) wrap.appendChild(h("button", { class: "more", type: "button", text: "Show 50 more", onclick: function () { appState.shown += 50; draw(); } }));
    }
    draw();
    return f;
  }

  function rateTable(groupFn, title, minN) {
    var g = {};
    ROWS.forEach(function (r) {
      var k = groupFn(r); g[k] = g[k] || { n: 0, rep: 0, int: 0, rej: 0 };
      g[k].n++; if (isReply(r)) g[k].rep++; if (r.status === "interview" || r.status === "assessment") g[k].int++; if (r.status === "rejected" || r.status === "closed") g[k].rej++;
    });
    var arr = Object.keys(g).map(function (k) { return [k, g[k]]; }).filter(function (x) { return x[1].n >= (minN || 1); })
      .sort(function (a, b) { return b[1].rep / b[1].n - a[1].rep / a[1].n || b[1].n - a[1].n; });
    return h("div", { class: "tbl-wrap" }, h("table", { class: "dt keep" },
      h("thead", null, h("tr", null, h("th", { text: title }), h("th", { class: "num", text: "Apps" }), h("th", { class: "num", text: "Replies" }), h("th", { class: "num", text: "Rate" }), h("th", { class: "num", text: "Int/OA" }))),
      h("tbody", null, arr.map(function (x) {
        return h("tr", null, h("td", { text: x[0] }), h("td", { class: "num", text: x[1].n }), h("td", { class: "num", text: x[1].rep }), h("td", { class: "num", text: pct(x[1].rep, x[1].n) }), h("td", { class: "num", text: x[1].int }));
      }))));
  }

  function viewInsights() {
    var f = h("div", null, pageHead("Insights", "Computed from all " + ROWS.length + " applications."));
    var first = D.first_day, days = [];
    for (var d = first; d <= TODAY; d = addDays(d, 1)) days.push(d);
    var perDay = count(ROWS, function (r) { return r.applied; });
    var rejDay = count(ROWS.filter(function (r) { return r.status === "rejected" || r.status === "closed"; }), function (r) { return r.updated; });
    function sec(title, note, body) { return h("section", { class: "panel" }, h("h2", { text: title }), note ? h("p", { class: "muted fine", text: note }) : null, body); }
    f.appendChild(sec("Applications per day", "By submission date (" + D.tz_label + ").", columns(days.map(function (d) { return { label: dayLabel(d), short: d.slice(8) + "/" + d.slice(5, 7), value: perDay[d] || 0 }; }), { label: "Applications per day" })));
    f.appendChild(sec("Rejections and closures over time", "By the date the rejection or closure was recorded.", columns(days.map(function (d) { return { label: dayLabel(d), short: d.slice(8) + "/" + d.slice(5, 7), value: rejDay[d] || 0 }; }), { cls: "rej", label: "Rejections per day" })));
    var byCountry = count(ROWS, function (r) { return r.country; });
    var byLoc = count(ROWS.filter(function (r) { return r.location && r.location !== r.country; }), function (r) { return r.location; });
    var bySource = count(ROWS, function (r) { return r.source; });
    function toItems(m, limit) {
      return Object.keys(m).map(function (k) { return { label: k, value: m[k], text: m[k] + " · " + pct(m[k], ROWS.length) }; }).sort(function (a, b) { return b.value - a.value; }).slice(0, limit || 99);
    }
    f.appendChild(h("div", { class: "grid2" },
      sec("By country", "“Not stated” means the posting title gave no location.", hbars(toItems(byCountry))),
      sec("By city (top 12)", null, hbars(toItems(byLoc, 12)))));
    f.appendChild(h("div", { class: "grid2" },
      sec("By source / portal", null, hbars(toItems(bySource, 14))),
      sec("Status funnel", "Each step counts the applications that reached it or beyond.", funnel())));
    f.appendChild(h("div", { class: "grid2" },
      sec("Response rate by source", "Sources with at least 3 applications. Replies = rejections, closures, interviews, assessments.", rateTable(function (r) { return r.source; }, "Source", 3)),
      sec("Response rate by country", null, rateTable(function (r) { return r.country; }, "Country", 1))));
    var companyCap = activeCompanyCap();
    f.appendChild(sec(companyCap ? ("Companies near the " + companyCap + "-application cap") : "Companies with the most applications", "Counts every submitted role per company, including rejected ones.", capList()));
    return f;
  }
  function funnel() {
    var n = ROWS.length;
    var ack = ROWS.filter(function (r) { return r.status !== "submitted"; }).length;
    var rep = ROWS.filter(isReply).length;
    var prog = ROWS.filter(function (r) { return r.status === "interview" || r.status === "assessment"; }).length;
    var steps = [["Submitted", n], ["Acknowledged+", ack], ["Any reply", rep], ["Interview / OA", prog]];
    return hbars(steps.map(function (s) { return { label: s[0], value: s[1], text: s[1] + " · " + pct(s[1], n) }; }));
  }
  function activeCompanyCap() {
    var cap = D && D.cap_per_company;
    return (typeof cap === "number" && cap > 0) ? cap : null;
  }
  function capList() {
    var g = {}, names = {};
    ROWS.forEach(function (r) { var k = coKey(r.company); g[k] = (g[k] || 0) + 1; names[k] = names[k] || r.company.replace(/\s*\([^)]*\)/g, ""); });
    var cap = activeCompanyCap();
    var arr = Object.keys(g).sort(function (a, b) { return g[b] - g[a] || names[a].localeCompare(names[b]); });
    if (cap) arr = arr.filter(function (k) { return g[k] >= cap - 1; });
    else arr = arr.filter(function (k) { return g[k] >= 3; }).slice(0, 12);
    if (!arr.length) return h("p", { class: "muted", text: cap ? ("No company is at " + (cap - 1) + " or more.") : "No company has 3 or more applications." });
    var head = cap
      ? h("thead", null, h("tr", null, h("th", { text: "Company" }), h("th", { text: "Used" }), h("th", { class: "num", text: "Slots left" })))
      : h("thead", null, h("tr", null, h("th", { text: "Company" }), h("th", { class: "num", text: "Applications" })));
    return h("div", { class: "tbl-wrap" }, h("table", { class: "dt keep" },
      head,
      h("tbody", null, arr.map(function (k) {
        var used = g[k];
        if (!cap) return h("tr", null, h("td", { text: names[k] }), h("td", { class: "num", text: String(used) }));
        var left = Math.max(0, cap - used);
        return h("tr", null, h("td", { text: names[k] }), h("td", null, h("span", { class: "cap-dots" + (left === 0 ? " full" : ""), text: new Array(Math.min(used, 6) + 1).join("● ").trim() }), " ", h("span", { class: "muted fine", text: used + "/" + cap })), h("td", { class: "num", text: left === 0 ? (used > cap ? "0 (over)" : "0") : left }));
      }))));
  }

  function viewActions() {
    var f = h("div", null, pageHead("Action needed", "Things waiting on a decision, sign-in or detail only you can provide."));
    var order = { high: 0, medium: 1, low: 2 }, names = { high: "Do soon", medium: "Waiting on you", low: "When you have time" };
    var items = D.actions.slice().sort(function (a, b) { return order[a.priority] - order[b.priority] || String(a.due || "z").localeCompare(String(b.due || "z")); });
    if (!items.length) f.appendChild(h("p", { class: "muted", text: "Nothing is waiting on you." }));
    var cur = "", list;
    items.forEach(function (a) {
      if (a.priority !== cur) { cur = a.priority; f.appendChild(h("h2", { class: "day-h", text: names[cur] })); list = h("ul", { class: "list" }); f.appendChild(list); }
      var due = a.due ? "Due " + dayLabel(tzDate(new Date(a.due))) + ", " + timeLabel(new Date(a.due)) + " " + tzShort() : "";
      list.appendChild(h("li", { class: "item " + a.priority }, h("h3", { text: a.title }), a.detail ? h("p", { text: a.detail }) : null, due ? h("p", null, h("b", { text: due })) : null));
    });
    if (D.resolved_actions && D.resolved_actions.length) f.appendChild(h("p", { class: "muted fine", text: "Resolved automatically since the last list: " + D.resolved_actions.join("; ") }));
    return f;
  }

  function viewDigest() {
    var f = h("div", null, pageHead("Daily digest", "One section per day, newest first. “Replies” are rejections, closures, interviews and assessments recorded that day."));
    var days = [];
    for (var d = TODAY; d >= D.first_day; d = addDays(d, -1)) days.push(d);
    var cum = 0, cumByDay = {};
    for (var d2 = D.first_day; d2 <= TODAY; d2 = addDays(d2, 1)) { cum += ROWS.filter(function (r) { return r.applied === d2; }).length; cumByDay[d2] = cum; }
    var events = D.upcoming;
    days.forEach(function (day, idx) {
      var sub = ROWS.filter(function (r) { return r.applied === day; });
      var rep = ROWS.filter(function (r) { return r.updated === day && isReply(r); });
      var acks = ROWS.filter(function (r) { return r.updated === day && r.status === "acknowledged"; });
      var evs = events.filter(function (e) { return tzDate(new Date(e.start)) === day; });
      if (!sub.length && !rep.length && !evs.length && day !== TODAY) return;
      var body = h("div", { class: "body" });
      body.appendChild(h("h4", { text: "Submitted · " + sub.length }));
      if (sub.length) {
        var byC = count(sub, function (r) { return r.country; }), byS = count(sub, function (r) { return r.source; });
        body.appendChild(h("p", { class: "muted fine", text: "By country: " + Object.keys(byC).sort(function (a, b) { return byC[b] - byC[a]; }).map(function (k) { return k + " " + byC[k]; }).join(", ") + ". By source: " + Object.keys(byS).sort(function (a, b) { return byS[b] - byS[a]; }).slice(0, 6).map(function (k) { return k + " " + byS[k]; }).join(", ") + "." }));
        var names = []; var seen = {};
        sub.slice().reverse().forEach(function (r) { var n = r.company.replace(/\s*\([^)]*\)/g, ""); if (!seen[n]) { seen[n] = 1; names.push(n); } });
        body.appendChild(h("p", { text: names.slice(0, 40).join(", ") + (names.length > 40 ? " and " + (names.length - 40) + " more" : "") }));
      } else body.appendChild(h("p", { class: "muted", text: "No applications." }));
      body.appendChild(h("h4", { text: "New replies · " + rep.length }));
      body.appendChild(rep.length ? h("ul", null, rep.map(function (r) { return h("li", null, h("b", { text: r.company }), " (" + r.role + ") ", chip(r.status, r.status_label || SLABEL[r.status])); })) : h("p", { class: "muted", text: "None recorded." }));
      if (acks.length) body.appendChild(h("p", { class: "muted fine", text: acks.length + " automatic acknowledgements recorded." }));
      var show = evs.slice();
      if (day === TODAY) show = show.concat(futureEvents().filter(function (e) { return tzDate(new Date(e.start)) !== TODAY && tzDate(new Date(e.start)) <= addDays(TODAY, 7); }));
      body.appendChild(h("h4", { text: day === TODAY ? "Today and the next 7 days" : "Interviews and assessments that day" }));
      body.appendChild(show.length ? h("ul", null, show.map(function (e) { var i = eventInfo(e); return h("li", null, h("b", { text: dayLabel(i.day) + ", " + i.when }), " " + e.title); })) : h("p", { class: "muted", text: "None." }));
      f.appendChild(h("details", { class: "day", open: idx < 3 }, h("summary", null, dayLabel(day, true) + (day === TODAY ? " (today)" : ""), h("span", { class: "sub", text: sub.length + " submitted · " + rep.length + " replies · total " + cumByDay[day] })), body));
    });
    return f;
  }

  // ---------- router
  var RENDER = { overview: viewOverview, upcoming: viewUpcoming, applications: viewApplications, insights: viewInsights, actions: viewActions, digest: viewDigest };
  function route() {
    if (!D) return;
    var v = (location.hash.replace(/^#\/?/, "").split(/[?/]/)[0]) || "overview";
    if (VIEWS.indexOf(v) === -1) v = "overview";
    document.querySelectorAll("#tabs a").forEach(function (a) { if (a.dataset.view === v) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
    root.replaceChildren(RENDER[v]());
    document.title = v.charAt(0).toUpperCase() + v.slice(1) + " · " + (D.title || "Job search dashboard");
    window.scrollTo(0, 0);
  }
  window.addEventListener("hashchange", route);

  fetch("data.json?v=" + Date.now(), { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }).then(function (data) {
    D = data; ROWS = data.rows; TZ = data.timezone || "UTC"; TODAY = tzDate(new Date());
    document.querySelectorAll("[data-title]").forEach(function (el) { el.textContent = D.title || "Job search dashboard"; });
    var last = ROWS.reduce(function (m, r) { return r.applied > m ? r.applied : m; }, "");
    var b = document.getElementById("actions-badge");
    if (D.actions.length) { b.textContent = D.actions.length; b.hidden = false; }
    document.getElementById("foot-updated").textContent = "Last updated " + D.generated_label + ". Times are " + D.tz_label + ".";
    route();
  }).catch(function (e) {
    root.replaceChildren(h("div", { class: "err", text: "Could not load the dashboard data (" + e.message + "). Try reloading." }));
  });
})();

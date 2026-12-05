"""The scenarios. Each one gets a fresh lobby server (own database, local ports), its own players and
games, and records checks (PASS/FAIL, warnings) and evidence lines.

    @scenario(name, group, game=True|False, suites=(...), desc="...")

game=False scenarios use no game or lobby/tools/stub_game.py (seconds per match); game=True ones play
real matches with t5dr.exe (about a minute each with one round).
"""
import getpass
import hashlib
import io
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import zipfile

from e2e_flows import (accept, close_window, create_room, fight_started, found_both, fps_check, game_exit_code, kill_game, latest,
                   leave, log_has, login, match_row, parse_segment, profile, queue_match, rematch,
                   server_says, started_both, wait_fight, wait_results, STUB_MATCH_SECONDS)
import core                                  # launcher/core.py (on the path through e2e_harness)
from e2e_harness import Abort, Skip

SCENARIOS = []


class Scenario:
    def __init__(self, fn, name, group, game, suites, desc, needs):
        self.fn, self.name, self.group, self.game, self.suites, self.desc, self.needs = (fn, name, group, game, suites,
                                                                                         desc, needs)


def scenario(name, group, game=False, suites=("full",), desc="", needs=None):
    def deco(fn):
        SCENARIOS.append(Scenario(fn, name, group, game, tuple(suites) + ("full",) if "full" not in suites else
                                  tuple(suites), desc, needs))
        return fn
    return deco


# Server settings: real-game scenarios play one round (T5L_ROUNDS, --rounds), stub ones are instant.
def game_server(ctx, **extra):
    env = {"T5L_ROUNDS": ctx.run.rounds, "T5L_MIN_MATCH_SECONDS": 10, "T5L_RESULT_TIMEOUT": 40,
           "T5L_RECONNECT_GRACE": 30, "T5L_PAIR_COOLDOWN": 0}
    env.update(extra)
    return ctx.start_server(**env)


def stub_server(ctx, **extra):
    env = {"T5L_MIN_MATCH_SECONDS": 0, "T5L_RESULT_TIMEOUT": 10, "T5L_RECONNECT_GRACE": 10, "T5L_PAIR_COOLDOWN": 0}
    env.update(extra)
    return ctx.start_server(**env)


def features():
    """Optional features of the lobby in this tree (the scenarios for unmerged branches look here)."""
    try:
        from t5lobby.server import lobby as srv
        return set(srv.FEATURES)
    except Exception:          # noqa: BLE001
        return set()


def other_build(p):
    from t5lobby.buildid import BuildInfo
    b, _err = p.tab._build_info()
    return BuildInfo(b.elf_sha1, "e2e-other-build", "e2e-other")


# ============================================================================== 1. accounts and login
@scenario("accounts_login", "1 accounts", suites=("quick", "lobby"),
          desc="register, saved login after a launcher restart, log out (keep / forget), wrong password, guest, name rules")
def accounts_login(ctx):
    stub_server(ctx)
    pw = "alice-pass-1"
    a = ctx.player("E2E Alice", kind="stub", password=pw)
    login(ctx, a, "register")
    me = a.me or {}
    ctx.check("register: logged in with an account", me.get("guest") is False, f"me {me.get('name')} guest {me.get('guest')}")
    ctx.check("register: 8 recovery codes shown once", len(a.codes) == 1 and len(a.codes[0]) == 8, f"{len(a.codes)} window(s)")
    ctx.wait(lambda: a.action_on("ranked"), 5, "account: Ranked match button enabled")
    saved = a.tab._saved_session()
    cfg_text = open(a.tab.cfg_path, encoding="utf-8").read()
    ctx.check("remember me: a login token is saved, never the password",
              bool(saved and saved.get("token")) and pw not in cfg_text, f"saved {bool(saved)}")
    a.logout(forget=False)
    ctx.wait(lambda: a.tab.client is None, 10, "log out")
    ctx.check("log out (keep the saved login): token still saved", a.tab._saved_session() is not None)
    # the launcher starts again: a new Online tab on the same per-user folder logs in by itself
    a2 = ctx.player("E2E Alice", kind="stub", password=pw, tag="restart", user_dir=a.user_dir)
    a2.tab.try_saved_login()
    ctx.wait(lambda: a2.logged_in(), 15, "launcher restart: logged in with the saved login")
    ctx.check("status says it used the saved login", a2.saw_status("saved login"), a2.status_text())
    token = (a2.tab._saved_session() or {}).get("token")
    a2.logout(forget=True)
    ctx.wait(lambda: a2.tab.client is None, 10, "log out and forget")
    ctx.check("forget: the token is gone from online.json", a2.tab._saved_session() is None)
    ctx.sleep(1.0)
    # the forgotten token must be dead on the server too
    from t5lobby.client import LobbyClient
    from t5lobby import proto
    from t5lobby.proto import LobbyError
    b, _ = a2.tab._build_info()
    c = LobbyClient(ctx.server.addr, b)
    try:
        c.connect()
        try:
            c.login_session(token)
            ctx.check("forgotten token refused by the server", False, "it still logs in")
        except LobbyError as e:
            ctx.check("forgotten token refused by the server", e.code == proto.E_AUTH, f"{e.code}: {e.msg}")
    finally:
        c.close()
    # wrong password, then the right one
    a3 = ctx.player("E2E Alice", kind="stub", password=pw, tag="pw", user_dir=a.user_dir)
    t = time.time()
    a3.login("wrong-password-9")
    ctx.wait(lambda: a3.saw_status("wrong name or password", t), 10, "wrong password: refused with a clear message")
    ctx.check("wrong password: not logged in", not a3.logged_in())
    a3.login()
    ctx.wait(lambda: a3.logged_in(), 15, "right password: logged in")
    # a second account with the same name is refused
    x = ctx.player("e2e alice", kind="stub", password="other-pass-2", tag="dup")
    t = time.time()
    x.register()
    ctx.wait(lambda: x.saw_status("taken|online", t), 10, "register a taken name: refused")
    ctx.check("taken name: not logged in", not x.logged_in())
    # guests
    g = ctx.player("E2E Guest", kind="stub")
    login(ctx, g, "guest")
    ctx.check("guest: logged in as a guest", (g.me or {}).get("guest") is True)
    ctx.check("guest: Ranked match disabled, Quick match enabled", not g.action_on("ranked") and g.action_on("quick"))
    g2 = ctx.player("E2E ALICE", kind="stub", tag="guestname")
    t = time.time()
    g2.login_guest()
    ctx.wait(lambda: g2.saw_status("belongs to an account|online", t), 10, "guest with an account's name: refused")
    g3 = ctx.player("Admin", kind="stub")
    t = time.time()
    g3.login_guest()
    ctx.wait(lambda: g3.saw_status("reserved", t), 10, "reserved name (Admin): refused")
    ctx.note(f"accounts: {a.name} registered, saved-login restart, forget, wrong password, guest {g.name}")


@scenario("accounts_same_account", "1 accounts", suites=("quick", "lobby"),
          desc="the same account logged in on two PCs: idle and during a running match (stub games)")
def accounts_same_account(ctx):
    # (a lone report that favours its sender waits until T5L_MAX_MATCH_SECONDS after the start -- lobby-hardening;
    # 40 s here instead of 420 so the take-over's outcome comes within the scenario)
    stub_server(ctx, T5L_MAX_MATCH_SECONDS=40)
    pw = "dana-pass-1"
    d1 = ctx.player("E2E Dana", kind="stub", password=pw, tag="pc1")
    login(ctx, d1, "register")
    d2 = ctx.player("E2E Dana", kind="stub", password=pw, tag="pc2")
    t = time.time()
    login(ctx, d2, "account")
    ctx.wait(lambda: d1.events_of("kicked", t), 10, "PC 1 is told: logged in from another place")
    ctx.wait(lambda: d1.tab.client is None, 10, "PC 1's tab shows it is no longer connected")
    ctx.check("PC 1 status names the reason", d1.saw_status("another place", t), d1.status_text())
    ctx.sleep(4)
    ctx.check("PC 1 does not reconnect and fight for the session", d1.tab.client is None and not d1.events_of("reconnected"))
    ctx.check("PC 2 stays logged in", d2.logged_in())
    # during a match: the match moves to the new connection
    e = ctx.player("E2E Eve", kind="stub", env={"T5_STUB_SECONDS": 6})
    login(ctx, e, "guest")
    d2.app.settings["extra_env"] += "\nT5_STUB_SECONDS=6"
    mid = queue_match(ctx, d2, e, "quick")
    ctx.wait(lambda: d2.game_running(), 20, "PC 2's game runs")
    d3 = ctx.player("E2E Dana", kind="stub", password=pw, tag="pc3")
    t = time.time()
    login(ctx, d3, "account")
    ctx.wait(lambda: d2.events_of("kicked", t), 10, "PC 2 is told: logged in from another place")
    ctx.wait(lambda: any(ev.get("match") == mid and ev.get("resumed") for ev in d3.events_of("match_start", t)), 10,
             "PC 3 takes over the running match (match_start, resumed)")
    ctx.check("PC 3's lobby status is 'playing'", (d3.me or {}).get("status") == "playing", (d3.me or {}).get("status"))
    ok = ctx.wait(lambda: e.matches.get(mid, {}).get("status") and d3.matches.get(mid, {}).get("status"), 120,
                  "the match is settled on the opponent's and on PC 3's side")
    if ok:
        ctx.note(f"take-over mid-match: settled as {e.matches[mid].get('status')} ({e.matches[mid].get('reason')}), "
                 f"blame {e.matches[mid].get('blame')} -- PC 3 has no game, PC 2's game finished it but PC 2 was kicked")
    ctx.check("server process still runs", ctx.server.proc.poll() is None)


@scenario("server_restart", "1 accounts", suites=("quick", "lobby"),
          desc="lobby server restarts while players are in the lobby and while a match runs; log in again, play on")
def server_restart(ctx):
    stub_server(ctx)
    a = ctx.player("E2E Frank", kind="stub", password="frank-pass-1", env={"T5_STUB_SECONDS": 8})
    b = ctx.player("E2E Gina", kind="stub", env={"T5_STUB_SECONDS": 8})
    login(ctx, a, "register")
    login(ctx, b, "guest")
    t = time.time()
    ctx.server.restart(down_seconds=2.0)
    ctx.note("server restarted (idle lobby)")
    ctx.wait(lambda: a.events_of("reconnecting", t) and b.events_of("reconnecting", t), 15,
             "both clients notice and try to reconnect")
    ctx.wait(lambda: a.tab.client is None and b.tab.client is None, 90,
             "the restarted server forgot the sessions: both tabs show 'not connected'")
    ctx.check("status says the lobby connection was lost", a.saw_status("Lost the lobby connection", t), a.status_text())
    a.tab.do_login("session", session=(a.tab._saved_session() or {}).get("token"))
    ctx.wait(lambda: a.logged_in(), 15, "account: logged in again with the saved login after the restart")
    login(ctx, b, "guest")
    # a match while the server restarts
    mid = queue_match(ctx, a, b, "quick")
    ctx.wait(lambda: a.game_running() and b.game_running(), 20, "both stub games run")
    t = time.time()
    ctx.server.restart(down_seconds=2.0)
    ctx.note(f"server restarted during match {mid}")
    ctx.wait(lambda: a.tab.client is None and b.tab.client is None, 90, "both lose the lobby after the restart")
    a.tab.do_login("session", session=(a.tab._saved_session() or {}).get("token"))
    login(ctx, b, "guest")
    ctx.wait(lambda: a.logged_in() and b.logged_in(), 20, "both back in the lobby")
    ctx.sleep(10)   # the stub match goes on; its result has no match on the new server
    ctx.check("the tabs survived the lost match (still logged in)", a.logged_in() and b.logged_in())
    ctx.note(f"after the restart: {a.name} status {a.status_text()!r}; {b.name} status {b.status_text()!r}")
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 30, "Quick match available again on both")
    mid2 = queue_match(ctx, a, b, "quick")
    ok = ctx.wait(lambda: a.matches.get(mid2, {}).get("status") and b.matches.get(mid2, {}).get("status"),
                  150, "the next match after the restart gets a result")
    if ok:
        ctx.check("next match confirmed", a.matches[mid2]["status"] == "confirmed", a.matches[mid2].get("status"))


# ============================================================================== 2. quick match
@scenario("lobby_drop", "1 accounts", suites=("quick", "lobby"),
          desc="the lobby connection drops mid-match: back within the grace time the match carries on and counts; "
               "away for good it is a forfeit for the one who dropped")
def lobby_drop(ctx):
    stub_server(ctx, T5L_RECONNECT_GRACE=8, T5L_PLACEMENT=1)
    # (the old per-game protocol: this is about the lobby connection, not about sets -- bo3_* cover those)
    a = ctx.player("E2E Ida", kind="stub", password="ida-pass-1", env={"T5_STUB_SECONDS": 12}, sets=False)
    b = ctx.player("E2E Jan", kind="stub", password="jan-pass-1", env={"T5_STUB_SECONDS": 12}, sets=False)
    login(ctx, a, "register")
    login(ctx, b, "register")
    mid = queue_match(ctx, a, b, "ranked")
    ctx.wait(lambda: a.game_running() and b.game_running(), 20, "both games run")
    t = time.time()
    a.client._loop.call_soon_threadsafe(a.client._writer.transport.abort)      # the line drops (no FIN, no logout)
    ctx.wait(lambda: a.events_of("reconnected", t), 30, "the launcher resumes the session by itself")
    ctx.wait(lambda: any(ev.get("code") == "opponent_dropped" for ev in b.events_of("notice", t)), 10,
             "the opponent is told and waits", fail=False)
    wait_results(ctx, mid, (a, b), 120)
    ctx.check("back in time: the match counts (confirmed, rated)", a.matches[mid].get("status") == "confirmed" and
              a.matches[mid].get("rating"), f"{a.matches[mid].get('status')} {a.matches[mid].get('reason')}")
    for p in (a, b):
        leave(ctx, p)
    ctx.wait(lambda: a.action_on("ranked") and b.action_on("ranked"), 30, "both free again")
    # away for good: the dropped launcher does not come back (reconnect off), the grace time runs out
    mid2 = queue_match(ctx, a, b, "ranked")
    ctx.wait(lambda: a.game_running() and b.game_running(), 20, "both games run (match 2)")
    ctx.sleep(2)
    a.client.reconnect_window = 0
    a.client._loop.call_soon_threadsafe(a.client._writer.transport.abort)
    ok = ctx.wait(lambda: b.matches.get(mid2, {}).get("status"), 150, "the match is settled without the dropped player")
    if ok:
        mb = b.matches[mid2]
        ctx.check("away for good: forfeit for the dropped player (or the result the games reached)",
                  (mb.get("status") == "forfeit" and mb.get("reason") == "disconnect" and mb.get("blame") == "opponent")
                  or mb.get("status") in ("onesided", "confirmed"),
                  f"{mb.get('status')} {mb.get('reason')} blame {mb.get('blame')}")


@scenario("quick_match", "2 quick match", game=True, suites=("game",),
          desc="queue, blind found (ping only), accept/accept, the reveal, a real match, confirmed, Leave")
def quick_match(ctx):
    game_server(ctx)
    a = ctx.player("E2E Ann")
    b = ctx.player("E2E Ben")
    login(ctx, a)
    login(ctx, b)
    t = time.time()
    a.press("quick")
    ctx.sleep(0.3)
    b.press("quick")
    mid = found_both(ctx, a, b, t)
    ma = a.matches[mid]
    ctx.check("found: blind (no opponent name, no side)", ma.get("blind") and ma.get("opponent_at_found") is None,
              f"blind {ma.get('blind')}, opponent {ma.get('opponent_at_found')}")
    ctx.check("found: the ping estimate is shown", "ping" in a.tab.bar_text.get().lower() and "E2E Ben" not in a.tab.bar_text.get(),
              a.tab.bar_text.get())
    accept(ctx, a, mid)
    ctx.sleep(1.0)
    ctx.check("one accepted: still blind for both", "revealed" not in a.matches[mid] and "revealed" not in b.matches[mid])
    ctx.wait(lambda: b.saw_status("opponent accepted", t), 5, "the other player is told 'Your opponent accepted'", fail=False)
    accept(ctx, b, mid)
    ctx.wait(lambda: a.matches[mid].get("opponent") == "E2E Ben" and b.matches[mid].get("opponent") == "E2E Ann", 10,
             "both accepted: match_reveal names the opponent")
    started_both(ctx, a, b, mid)
    ctx.check("match line shows the opponent and the ping", "vs E2E Ben" in a.tab.match_var.get(), a.tab.match_var.get())
    wait_fight(ctx, mid, (a, b))
    wait_results(ctx, mid, (a, b))
    row = match_row(ctx, mid, (a, b), "confirmed", "quick match")
    fps_check(ctx, row, (a, b))
    ctx.check("casual: no rating change", a.matches[mid].get("rating") is None and not a.matches[mid].get("ranked"))
    ctx.wait(lambda: a.bar_button("Rematch") and a.bar_button("Leave") and a.bar_button("Block"), 10,
             "result bar: Rematch, Leave, Block")
    t = time.time()
    leave(ctx, a)
    ctx.wait(lambda: b.events_of("set_end", t) or b.events_of("rematch", t), 10, "the opponent is told the set ended")
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 15, "both can search again")


@scenario("quick_decline", "2 quick match", suites=("quick", "lobby"),
          desc="one side declines the found match: the other goes back into the queue and never learns the name")
def quick_decline(ctx):
    stub_server(ctx, T5L_READY_TIMEOUT=8)
    a = ctx.player("E2E Cleo", kind="stub")
    b = ctx.player("E2E Dirk", kind="stub")
    login(ctx, a)
    login(ctx, b)
    t = time.time()
    a.press("quick")
    ctx.sleep(0.3)
    b.press("quick")
    mid = found_both(ctx, a, b, t)
    accept(ctx, a, mid)
    ctx.wait(lambda: b.bar_button("Decline") is not None, 10, "Decline button")
    b.click("Decline")
    ctx.wait(lambda: a.matches[mid].get("cancel_reason") == "declined", 10, "the accepting player sees 'declined'")
    ctx.wait(lambda: (a.me or {}).get("status") == "queue", 10, "the accepting player is back in the queue")
    ctx.check("the decliner is idle", ctx.wait(lambda: (b.me or {}).get("status") == "idle", 10))
    ctx.check("the opponent's name was never sent", "revealed" not in a.matches[mid] and
              not any("E2E Dirk" in json.dumps(ev, default=str) for _t, ev in a.events if ev.get("match") == mid))
    ctx.check("no game was started", not a.games and not b.games)
    a.press("cancel")
    ctx.wait(lambda: (a.me or {}).get("status") == "idle", 10, "Stop searching")


@scenario("quick_timeout", "2 quick match", suites=("quick", "lobby"),
          desc="nobody / only one side accepts within the ready time")
def quick_timeout(ctx):
    stub_server(ctx, T5L_READY_TIMEOUT=6)
    a = ctx.player("E2E Hugo", kind="stub")
    b = ctx.player("E2E Iris", kind="stub")
    login(ctx, a)
    login(ctx, b)
    t = time.time()
    a.press("quick")
    ctx.sleep(0.3)
    b.press("quick")
    mid = found_both(ctx, a, b, t)
    accept(ctx, a, mid)
    ctx.wait(lambda: a.matches[mid].get("cancel_reason") == "ready_timeout", 15, "one accepted: cancelled after 6 s")
    ctx.wait(lambda: (a.me or {}).get("status") == "queue", 10, "the one who accepted keeps searching")
    ctx.wait(lambda: (b.me or {}).get("status") == "idle", 10, "the silent one is out of the queue")
    ctx.check("bar gone, status says nobody accepted in time", b.saw_status("in time", t), b.status_text())
    # the silent one queues again; this time nobody accepts
    t = time.time()
    b.press("quick")
    mid2 = found_both(ctx, a, b, t)
    ctx.wait(lambda: a.matches[mid2].get("cancel_reason") == "ready_timeout", 15, "nobody accepted: cancelled")
    ctx.wait(lambda: (a.me or {}).get("status") == "idle" and (b.me or {}).get("status") == "idle", 10,
             "nobody accepted: both out of the queue")


# ============================================================================== 3. ranked
# Ranked is a best-of-3 set since ranked-sets (docs/RANKED.md "Ranked sets"): the next game starts by itself after
# a countdown (no rematch vote), the characters stay locked, the rating changes once at the end of the set, and
# leaving mid-set loses it. The real-game set scenarios use planned winners: the planned winner's player presses
# attacks live while the fight runs, the other one stands still (ctx.plan, bot players; lobby/tools/set_session.py).
SET_NEXT = 6.0


def _set_of(p, mid):
    return (p.matches.get(mid) or {}).get("set") or {}


def _set_game(ctx, a, b, mid, label, timeout=None):
    """Play one game of a ranked set to its result; no game of a set changes a rating on its own."""
    if timeout is None:
        # 240 s for a game of one round to win; run.py --rounds 3: a bot set's 3-0 took 274 s once (the planned
        # loser stands still, the winner's random attacks take a while) -- 120 s per round to win, 240 at least
        timeout = max(240, 120 * int(ctx.run.rounds or 1))
    wait_fight(ctx, mid, (a, b), timeout=150)
    wait_results(ctx, mid, (a, b), timeout)
    return match_row(ctx, mid, (a, b), "confirmed", label)


def _rated_once(ctx, a, b, mids, ends, label):
    """No game but the deciding one carries a rating change; the deciding game's change is the set's (set_end)."""
    for p, e in zip((a, b), ends):
        early = [(p.matches.get(m) or {}).get("rating") for m in mids[:-1]]
        ctx.check(f"{label}: {p.name}: no rating change after the games before the last", all(r is None for r in early),
                  early)
        last = ((p.matches.get(mids[-1]) or {}).get("rating") or {}).get("delta")
        whole = (e.get("rating") or {}).get("delta")
        ctx.check(f"{label}: {p.name}: the one change comes with the deciding game and is the set's",
                  last is not None and whole is not None and abs(last - whole) < 0.01, f"game {last}, set {whole}")


def _server_gap(ctx, mid, nxt):
    """Seconds from match `mid` confirmed to match `nxt` starting, by the lobby server's log, or None."""
    import datetime as _dt
    text = ctx.server.log_text() if ctx.server is not None else ""

    def at(pattern):
        m = re.search(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d{3}) .*" + pattern, text, re.M)
        return _dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S,%f") if m else None
    t0, t1 = at(rf"match {mid} confirmed"), at(rf"match {nxt} starts")
    return (t1 - t0).total_seconds() if t0 and t1 else None


def _next_set_game(ctx, a, b, mid, label):
    """Between two games: a countdown and "Leave set", no rematch vote; the next game starts by itself."""
    t_res = max(p.matches[mid].get("result") or 0 for p in (a, b))
    # (from the bar history too: under load the tab may show the set bar and replace it with the next game inside
    # one late poll, before the runner looks)
    since = min(p.matches[mid].get("result") or t_res for p in (a, b)) - 2.0
    ctx.wait(lambda: a.saw_bar("Leave set", since) and b.saw_bar("Leave set", since), 10,
             f"{label}: the set bar counts down and offers Leave set")
    ctx.check(f"{label}: no rematch vote between two games of a set",
              not a.saw_bar("Rematch", since) and not b.saw_bar("Rematch", since), [a.bar_labels(), b.bar_labels()])
    shown = (a.saw_bar("Leave set", since) or ("", []))[0]
    ctx.check(f"{label}: the countdown is shown", "starts in" in shown or "s" in shown, shown)
    since = t_res - 0.5
    ok = ctx.wait(lambda: latest(a, "match_start", since) and latest(b, "match_start", since), 40,
                  f"{label}: the next game starts by itself")
    if not ok:
        raise Abort("the set's next game did not start")
    nxt = latest(a, "match_start", since)["match"]
    dt = a.matches[nxt]["started"] - t_res
    srv = _server_gap(ctx, mid, nxt)
    how = "launcher events"
    if srv is not None:
        # the lobby's own clock (its log): under load the runner may read the result late and the start on time
        dt, how = srv, "lobby log"
    ctx.check(f"{label}: started {dt:.1f} s after the result (countdown {SET_NEXT:g} s)", SET_NEXT - 1.0 <= dt <= SET_NEXT + 12,
              f"{dt:.1f} s ({how})")
    ctx.check(f"{label}: continues in the running games", a.matches[nxt].get("cont"), a.matches[nxt].get("cont"))
    if not ((a.matches[mid].get("fight") or {}).get("pick") and getattr(ctx, "manual_pick", False)):
        # (game 1 picked in the game by the scenario: the lock is what it picked, not the lobby's fallback --
        # cs_ranked_lock checks that from both games' logs)
        ctx.check(f"{label}: the same characters and sides", _picks(a, b, nxt) == _picks(a, b, mid),
                  f"{_picks(a, b, mid)} -> {_picks(a, b, nxt)}")
    return nxt


def _play_set(ctx, a, b, mid, plan, label):
    """Play a ranked set to its end following plan ("AA", "ABA", ...). Returns (set_end of a, of b, game ids)."""
    t0 = min(p.matches.get(mid, {}).get("started") or time.time() for p in (a, b))   # (not before this set began: the last set's set_end can be a moment old)
    mids = [mid]
    for k in range(3):
        _set_game(ctx, a, b, mid, f"{label} game {k + 1}")
        s = _set_of(a, mid)
        ctx.note(f"{label} game {k + 1}: set {s.get('wins')} state {s.get('state')}")
        if a.events_of("set_end", t0) or s.get("state") == "ended" or not s.get("next"):
            break
        mid = _next_set_game(ctx, a, b, mid, f"{label} game {k + 2}")
        mids.append(mid)
    ctx.wait(lambda: a.events_of("set_end", t0) and b.events_of("set_end", t0), 20, f"{label}: the set ends")
    ea, eb = (latest(p, "set_end", t0) or {} for p in (a, b))
    _rated_once(ctx, a, b, mids, (ea, eb), label)
    want = [plan.count("A"), plan.count("B")]
    ctx.check(f"{label}: set decided as planned ({want[0]}-{want[1]}) after {len(plan)} games",
              ea.get("wins") == want and ea.get("games") == len(plan) and ea.get("result") == ("win" if want[0] > want[1]
                                                                                              else "loss"),
              f"{a.name}: {ea.get('result')} {ea.get('wins')} in {ea.get('games')} game(s), status {ea.get('status')}")
    for p, e in ((a, ea), (b, eb)):
        r = e.get("rating") or {}
        ctx.check(f"{label}: {p.name}'s rating changed once, at the end of the set",
                  e.get("rated") and r.get("delta") not in (None, 0), f"{r.get('before', {}).get('r')} -> "
                  f"{r.get('after', {}).get('r')} ({r.get('delta')}), rank {(r.get('rank_after') or {}).get('rank')} "
                  f"{r.get('event') or ''}")
    return ea, eb, mids


@scenario("ranked_set", "3 ranked", game=True, suites=("game",),
          desc="ranked best-of-3 set (2-1): game 1, the next games after a 6 s countdown (no vote), characters locked, "
               "one rating change at the end; Rematch = a new set (2-0); pair cooldown; leaving mid-set loses the set")
def ranked_set(ctx):
    game_server(ctx, T5L_PLACEMENT=1, T5L_PAIR_COOLDOWN=25)
    a = ctx.player("E2E Rin", password="rin-pass-1", char="jin", bot=True)
    b = ctx.player("E2E Kai", password="kai-pass-1", char="lili", bot=True)
    login(ctx, a, "register")
    login(ctx, b, "register")
    a.set_char("jin")
    b.set_char("lili")
    ctx.plan = (a, b, ["ABA", "AA", "A"])
    ctx.sleep(1)
    mid = queue_match(ctx, a, b, "ranked")
    s = _set_of(a, mid)
    ctx.check("a ranked queue match is a rated best-of-3 set, characters locked",
              s.get("rated") and s.get("best_of") == 3 and s.get("locked"), s)
    ctx.check("set 1 fighters are the picks", _picks(a, b, mid) == {"E2E Rin": "jin", "E2E Kai": "lili"}, _picks(a, b, mid))
    ctx.wait(lambda: str(a.tab.char_cb.cget("state")) == "disabled", 10, "character box greyed out in the set")
    t = time.time()
    a.call(a.client.set_char, "king")
    ctx.wait(lambda: a.saw_status("locked", t), 10, "changing the character mid-set is refused by the server")
    ea, _eb, mids = _play_set(ctx, a, b, mid, "ABA", "set 1")
    prof = profile(ctx, a) or {}
    ctx.check("profile: one ranked set counted (not three games)", prof.get("ranked_games") == 1,
              f"ranked_games {prof.get('ranked_games')}, record {prof.get('record')}, rank {prof.get('rank')}")
    # Rematch after a set = a new set
    t = time.time()
    ctx.wait(lambda: a.bar_button("Rematch") is not None and b.bar_button("Rematch") is not None, 20,
             "after the set: Rematch (a new set)")
    mid2 = rematch(ctx, a, b)
    ctx.check("the rematch is a new set", _set_of(a, mid2).get("id") != _set_of(a, mids[0]).get("id"),
              f"{_set_of(a, mids[0]).get('id')} -> {_set_of(a, mid2).get('id')}")
    _play_set(ctx, a, b, mid2, "AA", "set 2 (rematch)")
    prof = profile(ctx, a) or {}
    ctx.check("profile: two ranked sets", prof.get("ranked_games") == 2, f"ranked_games {prof.get('ranked_games')}")
    # the lobby's cooldown runs from the set's last result (server: pair_last), not from here (a profile query and
    # the set's end screen later, under load several seconds)
    t_last = max([ts for ts, e in a.events if e.get("t") in ("match_result", "set_end")] or [time.time()])
    leave(ctx, a)
    ctx.wait(lambda: str(a.tab.char_cb.cget("state")) == "readonly", 15, "character unlocked after the set")
    a.set_char("king")
    ctx.wait(lambda: a.action_on("ranked") and b.action_on("ranked"), 15, "Ranked match available again")
    t = time.time()
    a.press("ranked")
    ctx.sleep(0.3)
    b.press("ranked")
    mid3 = found_both(ctx, a, b, t, timeout=60)
    ctx.check("pair cooldown: matched again only after 25 s", time.time() - t_last >= 23, f"{time.time() - t_last:.1f} s")
    accept(ctx, a, mid3)
    accept(ctx, b, mid3)
    started_both(ctx, a, b, mid3)
    ctx.check("set 3: the new character", _picks(a, b, mid3).get("E2E Rin") == "king", _picks(a, b, mid3))
    _set_game(ctx, a, b, mid3, "set 3 game 1")
    # leaving between two games loses the set
    ctx.wait(lambda: b.bar_button("Leave set") is not None, 10, "set 3: Leave set offered between the games")
    t = time.time()
    b.answer_yes_no = True
    b.click("Leave set")
    ctx.wait(lambda: a.events_of("set_end", t) and b.events_of("set_end", t), 20, "set 3: Leave set ends the set")
    eb = latest(b, "set_end", t) or {}
    ctx.check("leaving mid-set loses the set (rating changes once)", eb.get("result") == "loss" and eb.get("status") == "forfeit"
              and (eb.get("rating") or {}).get("delta", 0) < 0, f"{eb.get('result')} {eb.get('status')} {eb.get('wins')}")
    ctx.check("no next game after leaving", not latest(a, "match_start", t), "")
    prof = profile(ctx, a) or {}
    ctx.note(f"after three sets: {a.name} {prof.get('rank')} {prof.get('rating')}, record {prof.get('record')}, "
             f"sets {len(prof.get('sets') or [])}")


def _picks(a, b, mid):
    """{player name: fighter key} of a started match (P1 = host = slot 0)."""
    m = a.matches.get(mid, {})
    f = m.get("fight") or {}
    if m.get("slot") is None:
        return {}
    mine, theirs = (f.get("p1"), f.get("p2")) if m["slot"] == 0 else (f.get("p2"), f.get("p1"))
    return {a.name: mine, b.name: theirs}


@scenario("ranked_per_game", "3 ranked", game=True, suites=("game",),
          desc='the old protocol ("sets": false in online.json, a 1.0.0 launcher): every ranked game rated, a rematch '
               "vote between games, characters locked")
def ranked_per_game(ctx):
    game_server(ctx, T5L_PLACEMENT=1)
    a = ctx.player("E2E Old1", password="old1-pass-1", char="paul", sets=False)
    b = ctx.player("E2E Old2", password="old2-pass-1", char="nina", sets=False)
    login(ctx, a, "register")
    login(ctx, b, "register")
    a.set_char("paul")
    b.set_char("nina")
    mid = queue_match(ctx, a, b, "ranked")
    ctx.check("not a rated set (old protocol)", not _set_of(a, mid).get("rated"), _set_of(a, mid))
    rating = {}
    for k in range(2):
        wait_fight(ctx, mid, (a, b))
        wait_results(ctx, mid, (a, b))
        match_row(ctx, mid, (a, b), "confirmed", f"ranked game {k + 1} (per game)")
        for p in (a, b):
            r = p.matches[mid].get("rating") or {}
            before = (r.get("before") or {}).get("r")
            ctx.check(f"game {k + 1}: {p.name}'s rating moved after this game", r.get("delta") not in (None, 0) and
                      (p.name not in rating or abs(before - rating[p.name]) < 1.0), f"{before} -> {(r.get('after') or {}).get('r')}")
            rating[p.name] = (r.get("after") or {}).get("r")
        if k == 0:
            ctx.check("a rematch vote, not a countdown", ctx.wait(lambda: a.bar_button("Rematch") is not None, 15) and
                      a.bar_button("Leave set") is None, a.bar_labels())
            mid = rematch(ctx, a, b)
            ctx.check("rematch: same characters (locked)", _picks(a, b, mid) == {"E2E Old1": "paul", "E2E Old2": "nina"},
                      _picks(a, b, mid))


@scenario("ranked_pair_cap", "3 ranked", suites=("quick", "lobby"),
          desc="anti win-trading cap (old protocol, per game): the 3rd ranked game of a pair within 24 h (cap 2) is "
               "casual, both told")
def ranked_pair_cap(ctx):
    stub_server(ctx, T5L_PAIR_CAP=2, T5L_PLACEMENT=1)
    a = ctx.player("E2E Jon", kind="stub", password="jon-pass-1", sets=False)
    b = ctx.player("E2E Liv", kind="stub", password="liv-pass-1", sets=False)
    login(ctx, a, "register")
    login(ctx, b, "register")
    mid = queue_match(ctx, a, b, "ranked")
    t = time.time()
    for k in range(3):
        wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
        m = a.matches[mid]
        if k < 2:
            ctx.check(f"game {k + 1}: ranked, rating moved", m.get("ranked") and m.get("rating"), f"ranked {m.get('ranked')}")
            t = time.time()
            mid = rematch(ctx, a, b)
        else:
            ctx.check("game 3: played as casual (pair cap)", not m.get("ranked") and not m.get("rating"),
                      f"ranked {m.get('ranked')}")
            ctx.check("both were told why", any(ev.get("code") == "pair_cap" for ev in a.events_of("notice", t)) and
                      any(ev.get("code") == "pair_cap" for ev in b.events_of("notice", t)))


@scenario("ranked_quit_mid_set", "3 ranked", game=True, suites=("game",),
          desc="ranked set: game 1 won by A, in game 2 B closes the game window (Alt+F4) -> B loses the set at once "
               "(forfeit), the rating changes once")
def ranked_quit_mid_set(ctx):
    game_server(ctx, T5L_PLACEMENT=1)
    a = ctx.player("E2E Max", password="max-pass-1", char="paul", bot=True)
    b = ctx.player("E2E Noa", password="noa-pass-1", char="nina", bot=True)
    login(ctx, a, "register")
    login(ctx, b, "register")
    a.set_char("paul")
    b.set_char("nina")
    ctx.plan = (a, b, ["AB"])
    t0 = time.time()
    mid = queue_match(ctx, a, b, "ranked")
    _set_game(ctx, a, b, mid, "game 1")
    mid = _next_set_game(ctx, a, b, mid, "game 2")
    wait_fight(ctx, mid, (a, b))
    ctx.sleep(10)
    n = close_window(b)
    ctx.note(f"game 2: WM_CLOSE to {b.name}'s game window ({n} window(s)), Alt+F4")
    ctx.wait(lambda: not b.game_running(), 20, "the closed game ends itself")
    ctx.check("closed game: exit code 7 (quit)", game_exit_code(b) == 7, f"exit code {game_exit_code(b)}")
    ctx.wait(lambda: a.events_of("set_end", t0) and b.events_of("set_end", t0), 60, "the set ends at once")
    eb, ea = latest(b, "set_end", t0) or {}, latest(a, "set_end", t0) or {}
    ctx.check("the quitter lost the set (forfeit), whatever the score", eb.get("result") == "loss" and
              ea.get("result") == "win" and eb.get("status") == "forfeit",
              f"{b.name}: {eb.get('result')} {eb.get('status')} {eb.get('wins')}; {a.name}: {ea.get('result')}")
    for p, e, sign in ((a, ea, 1), (b, eb, -1)):
        d = (e.get("rating") or {}).get("delta")
        ctx.check(f"{p.name}: one rating change for the set", d is not None and d * sign > 0, d)
    ctx.check("game 2 itself is a forfeit with the quitter blamed", b.matches.get(mid, {}).get("blame") == "you",
              f"{b.matches.get(mid, {}).get('status')} {b.matches.get(mid, {}).get('reason')} blame {b.matches.get(mid, {}).get('blame')}")
    hist = [h for m_, h in b.tab.driver.history if m_ == mid]
    ctx.check("the quitter's launcher reported 'quit' without asking", hist and hist[-1].get("source") == "quit" and
              not any(n_.get("kind") == "ask_result" for _t, n_ in b.notes), hist)


@scenario("ranked_room", "3 ranked", game=True, suites=("game",),
          desc="a ranked room plays best-of-3 sets: create, join, ready, a 2-0 set, rated once")
def ranked_room(ctx):
    game_server(ctx, T5L_PLACEMENT=1)
    a = ctx.player("E2E Ola", password="ola-pass-1", char="asuka", bot=True)
    b = ctx.player("E2E Pim", password="pim-pass-1", char="law", bot=True)
    login(ctx, a, "register")
    login(ctx, b, "register")
    a.set_char("asuka")
    b.set_char("law")
    ctx.plan = (a, b, ["BB"])
    box = a.call(a.client.create_room, "E2E ranked room", True)
    ctx.wait(lambda: box, 10, "ranked room created")
    rid = (box.get("ok") or {}).get("id")
    ctx.check("the room is ranked", (box.get("ok") or {}).get("ranked") is True, box.get("ok"))
    ctx.wait(lambda: b.tab.tv_rooms.exists(rid), 10, "the room shows in the other player's list")
    t = time.time()
    b.tab.tv_rooms.selection_set(rid)
    b.press("join")
    mid = found_both(ctx, a, b, t)
    ctx.check("room match: ranked, a rated set, not blind", a.matches[mid].get("ranked") and
              _set_of(a, mid).get("rated") and not a.matches[mid].get("blind"), _set_of(a, mid))
    accept(ctx, a, mid)
    accept(ctx, b, mid)
    started_both(ctx, a, b, mid)
    _play_set(ctx, a, b, mid, "BB", "room set")


def _set_sides(ctx, a, b, mid, label):
    """The lobby's sides of a set's first game against the games' own (netplay "connected (host, P1)"). -> a's slot."""
    ma, mb = a.matches[mid], b.matches[mid]
    sa, sb = ma.get("slot"), mb.get("slot")
    ctx.check(f"{label}: one P1, one P2 ({a.name} P{(sa or 0) + 1}, {b.name} P{(sb or 0) + 1})",
              sa in (0, 1) and sb == 1 - sa, f"{sa} / {sb}")
    want = {p.name: ("host" if s == 0 else "join", f"P{s + 1}") for p, s in ((a, sa), (b, sb)) if s in (0, 1)}
    got = {p.name: tuple((parse_segment(p.log_segment(mid))["connected"] or (None, None, None))[:2]) for p in (a, b)}
    ctx.check(f"{label}: the games connected with the lobby's sides", got == want, str(got))
    return sa


@scenario("ranked_sides", "3 ranked", game=True, suites=("game",),
          desc="1.1.7 random sides with the 1.1.6 launcher code (git tag v1.1.6 = the release zip's lobby/t5lobby): A's "
               "UDP round trip to the lobby 60 ms through a delay proxy, B's ~0 (1.1.6 server: B always P1); ranked "
               "sets from the queue until B has been P2 (at most 6, T5_E2E_SIDES_SETS), each set's sides from the lobby = the games' "
               "netplay roles, kept through the set, in sync, rated once for its winner whichever side; then Rematch = a "
               "new set with its sides drawn again")
def ranked_sides(ctx):
    from e2e_harness import LegShaper, ShapedDelay
    game_server(ctx, T5L_PLACEMENT=1, T5L_PAIR_COOLDOWN=1)
    leg = LegShaper()
    leg.rtt = 60.0                                  # (ShapedDelay holds each way leg.rtt / 2: a 60 ms round trip)
    far_udp = ShapedDelay(("127.0.0.1", ctx.server.udp), leg, "A to the lobby's UDP port")
    far_udp.start()
    try:
        old = os.environ.get("T5_E2E_SIDES_LOBBY", "v1.1.6")
        a = ctx.player("E2E SideFar", password="far-pass-1", char="jin", bot=True, lobby=old or None)
        b = ctx.player("E2E SideNear", password="near-pass-1", char="lili", bot=True, lobby=old or None)
        # A measures the lobby server (and its own relay) through the delay proxy: what the queue knows as its ping
        ctx.relay_routes[a.name] = {"main": far_udp.addr}
        login(ctx, a, "register")
        login(ctx, b, "register")
        if old:
            ctx.check(f"both run the {old} lobby code (the release's launcher)",
                      all(type(p.client).__module__.startswith("t5lobby_" + re.sub(r"[^A-Za-z0-9]", "", old))
                          for p in (a, b)), [type(p.client).__module__ for p in (a, b)])
        ctx.wait(lambda: (a.client.server_rtt or 0) >= 45 and b.client.server_rtt is not None, 40,
                 "server round trips measured")
        ra, rb = a.client.server_rtt, b.client.server_rtt
        ctx.check(f"B has the lower server round trip (A {ra} ms, B {rb} ms)",
                  ra is not None and rb is not None and rb + 30 < ra, f"A {ra}, B {rb}")
        plans = ["BB", "AA", "ABA", "BB", "AA", "BAB"][:max(1, int(os.environ.get("T5_E2E_SIDES_SETS") or 6))]
        ctx.plan = (a, b, plans)
        sides = []                                  # B's slot per set
        mid = None
        for k, plan in enumerate(plans):
            label = f"set {k + 1}"
            if k:
                for p in (a, b):
                    leave(ctx, p)
                ctx.wait(lambda: a.action_on("ranked") and b.action_on("ranked"), 30, f"{label}: Ranked match available")
                ctx.sleep(1.5)                      # (T5L_PAIR_COOLDOWN 1 s)
            mid = queue_match(ctx, a, b, "ranked")
            ctx.check(f"{label}: a rated best-of-3 set", _set_of(a, mid).get("rated"), _set_of(a, mid))
            wait_fight(ctx, mid, (a, b), timeout=150)
            a_slot = _set_sides(ctx, a, b, mid, label)
            sides.append(b.matches[mid].get("slot"))
            ctx.note(f"{label}: {b.name} (lower ping) is P{(sides[-1] or 0) + 1}, plan {plan}")
            ea, eb, _mids = _play_set(ctx, a, b, mid, plan, label)
            winner, loser = (a, b) if plan.count("A") == 2 else (b, a)
            ew, el = (ea, eb) if winner is a else (eb, ea)
            wslot = a_slot if winner is a else 1 - a_slot
            ctx.check(f"{label}: the winner ({winner.name}, P{wslot + 1}) gains, the loser loses",
                      ew.get("result") == "win" and (ew.get("rating") or {}).get("delta", 0) > 0 and
                      el.get("result") == "loss" and (el.get("rating") or {}).get("delta", 0) < 0,
                      f"{winner.name} {ew.get('result')} {(ew.get('rating') or {}).get('delta')}, "
                      f"{loser.name} {el.get('result')} {(el.get('rating') or {}).get('delta')}")
            if 1 in sides and 0 in sides:
                break
        ctx.check("the lower-ping player was P2 in at least one set (1.1.6: P1 every time)", 1 in sides,
                  f"{b.name}'s side per set: {['P%d' % (s + 1) for s in sides if s in (0, 1)]}")
        ctx.note(f"{b.name} (lower ping): P1 in {sides.count(0)} set(s), P2 in {sides.count(1)}")
        n_sets = len(sides)
        for p in (a, b):
            prof = profile(ctx, p) or {}
            ctx.check(f"{p.name}: profile counts {n_sets} ranked sets", prof.get("ranked_games") == n_sets,
                      f"ranked_games {prof.get('ranked_games')}, record {prof.get('record')}, rating {prof.get('rating')}")
        # Rematch after a set: a new set, its sides drawn again. (A launcher lets its game's session go at the set's
        # end -- match_driver._set_over, 1.1.5 -- so this rematch is a new netplay session whatever the coin says.)
        prev_slot = b.matches[mid].get("slot")
        ctx.plan = (a, b, plans[:n_sets] + ["AA"])       # (before the rematch: a bot reads it at match_start)
        mid2 = rematch(ctx, a, b)
        now_slot = b.matches[mid2].get("slot")
        ctx.note(f"rematch: {b.name} P{(prev_slot or 0) + 1} -> P{(now_slot or 0) + 1}, "
                 f"{'inside the running games' if a.matches[mid2].get('cont') else 'a new netplay session'}")
        ctx.check("rematch: a new set", _set_of(a, mid2).get("id") != _set_of(a, mid).get("id"),
                  f"{_set_of(a, mid).get('id')} -> {_set_of(a, mid2).get('id')}")
        wait_fight(ctx, mid2, (a, b), timeout=150)
        if not a.matches[mid2].get("cont"):
            _set_sides(ctx, a, b, mid2, "rematch set")
        else:
            ctx.check("rematch inside the running games: the same sides", now_slot == prev_slot,
                      f"{prev_slot} -> {now_slot}")
        _play_set(ctx, a, b, mid2, "AA", "rematch set")
    finally:
        far_udp.close()


# ============================================================================== 4. rooms
@scenario("room_flow", "4 rooms", game=True, suites=("game",),
          desc="room: create, join, ready, match, Rematch, then Ready again (a new session), match, Rematch "
               "(the 1.0.0 hang), leave the room, the host leaves")
def room_flow(ctx):
    game_server(ctx)
    a = ctx.player("E2E Quinn", char="bryan")
    b = ctx.player("E2E Rosa", char="xiaoyu")
    login(ctx, a)
    login(ctx, b)
    a.set_char("bryan")
    b.set_char("xiaoyu")
    create_room(a)
    ctx.wait(lambda: (a.me or {}).get("status") == "room", 10, "Create room")
    ctx.wait(lambda: len(b.tab.tv_rooms.get_children()) == 1, 10, "the room is listed for the other player")
    rid = b.tab.tv_rooms.get_children()[0]
    t = time.time()
    b.tab.tv_rooms.selection_set(rid)
    b.press("join")
    mid = found_both(ctx, a, b, t)
    ctx.check("room match: ready check, opponent named", a.matches[mid].get("ready_check") and
              a.matches[mid].get("opponent_at_found") == "E2E Rosa")
    accept(ctx, a, mid)
    accept(ctx, b, mid)
    started_both(ctx, a, b, mid)
    labels = ["room match 1", "rematch (same session)", "Ready again (new session)", "rematch after Ready again"]
    for k, label in enumerate(labels):
        if k > 0:
            if k == 2:
                # "Ready again": no rematch; the room starts its next match (a new netplay session)
                leave(ctx, a)
                ctx.wait(lambda: (a.me or {}).get("status") == "room" and (b.me or {}).get("status") == "room", 15,
                         "after declining the rematch both are still in the room")
                t = time.time()
                a.call(a.client.rematch)
                mid = found_both(ctx, a, b, t)
                accept(ctx, a, mid)
                accept(ctx, b, mid)
                started_both(ctx, a, b, mid)
                ctx.check("Ready again: a new session (not continued)", not a.matches[mid].get("cont"))
            else:
                mid = rematch(ctx, a, b)
                ctx.check(f"{label}: continues in the running session", a.matches[mid].get("cont"))
        wait_fight(ctx, mid, (a, b), timeout=120)
        wait_results(ctx, mid, (a, b))
        row = match_row(ctx, mid, (a, b), "confirmed", label)
        fps_check(ctx, row, (a, b))
    leave(ctx, b)
    ctx.wait(lambda: a.action_on("leave") or (a.me or {}).get("status") == "room", 15, "both back in the room")
    b.press("leave") if b.action_on("leave") else None
    ctx.wait(lambda: (b.me or {}).get("status") == "idle", 10, "Leave room")
    ctx.wait(lambda: any(r for r in a.client.rooms if (r.get("owner") or {}).get("name") == "E2E Quinn"), 10,
             "the room stays with its host")
    a.press("leave")
    ctx.wait(lambda: not a.client.rooms, 10, "the host leaves the empty room: it is gone")


@scenario("room_leave", "4 rooms", suites=("quick", "lobby"),
          desc="rooms: the host leaves (ownership moves), the last one leaves (room gone), Leave room is off "
               "during the ready check, a declined room match keeps both in the room")
def room_leave(ctx):
    stub_server(ctx)
    a = ctx.player("E2E Sam", kind="stub")
    b = ctx.player("E2E Tia", kind="stub")
    login(ctx, a)
    login(ctx, b)
    create_room(a)
    ctx.wait(lambda: len(b.tab.tv_rooms.get_children()) == 1, 10, "room listed")
    rid = b.tab.tv_rooms.get_children()[0]
    t = time.time()
    b.tab.tv_rooms.selection_set(rid)
    b.press("join")
    mid = found_both(ctx, a, b, t)
    ctx.wait(lambda: b.bar_button("Decline") is not None, 10, "ready check bar")
    ctx.check("Leave room is disabled during the ready check", not b.action_on("leave") and not a.action_on("leave"))
    b.click("Decline")
    ctx.wait(lambda: a.matches[mid].get("cancel_reason") == "declined", 10, "declined room match cancelled")
    ctx.wait(lambda: (a.me or {}).get("status") == "room" and (b.me or {}).get("status") == "room", 10,
             "both stay in the room after a decline")
    # play one stub match, then the host leaves
    t = time.time()
    a.call(a.client.rematch)
    mid = found_both(ctx, a, b, t)
    accept(ctx, a, mid)
    accept(ctx, b, mid)
    wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
    ctx.check("room stub match confirmed", a.matches[mid].get("status") == "confirmed", a.matches[mid].get("status"))
    leave(ctx, a)
    ctx.wait(lambda: a.action_on("leave"), 10, "host can leave the room")
    a.press("leave")
    ctx.wait(lambda: (a.me or {}).get("status") == "idle", 10, "host left")
    ctx.wait(lambda: any((r.get("owner") or {}).get("name") == "E2E Tia" for r in b.client.rooms), 10,
             "ownership moved to the one who stayed")
    b.press("leave")
    ctx.wait(lambda: not a.client.rooms and not b.client.rooms, 10, "last one left: the room is gone")


# ============================================================================== 5. rematch
@scenario("rematch_decline", "5 rematch", suites=("quick", "lobby"), desc="one side wants a rematch, the other leaves")
def rematch_decline(ctx):
    stub_server(ctx)
    a = ctx.player("E2E Uma", kind="stub")
    b = ctx.player("E2E Vic", kind="stub")
    login(ctx, a)
    login(ctx, b)
    mid = queue_match(ctx, a, b, "quick")
    wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
    t = time.time()
    a.click("Rematch")
    ctx.wait(lambda: b.bar_button("Rematch") is not None and "wants a rematch" in b.tab.bar_text.get(), 10,
             "the other player sees the offer")
    leave(ctx, b)
    ctx.wait(lambda: any(ev.get("state") == "declined" for ev in a.events_of("rematch", t)), 10, "the offer is declined")
    ctx.wait(lambda: a.bar_button("Rematch") is None, 5, "the rematch bar is gone")
    ctx.wait(lambda: a.events_of("set_end", t), 10, "the set ended")
    ctx.check("no second match started", len(a.events_of("match_start")) == 1)
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 10, "both free to search again")


@scenario("rematch_timeout", "5 rematch", suites=("quick", "lobby"), desc="the rematch window runs out")
def rematch_timeout(ctx):
    stub_server(ctx, T5L_REMATCH_WINDOW=6)
    a = ctx.player("E2E Wes", kind="stub")
    b = ctx.player("E2E Xen", kind="stub")
    login(ctx, a)
    login(ctx, b)
    mid = queue_match(ctx, a, b, "quick")
    wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
    t = time.time()
    a.click("Rematch")
    ctx.wait(lambda: any(ev.get("reason") == "expired" for ev in a.events_of("set_end", t)), 15,
             "after the 6 s window: set ends (expired)")
    ctx.check("no rematch started", len(a.events_of("match_start")) == 1)
    t = time.time()
    box = b.call(b.client.rematch, mid, True, False)
    ctx.wait(lambda: box, 10)
    ctx.check("a late Rematch is refused (the match is over)", "err" in box or b.saw_status("over", t), b.status_text())


@scenario("rematch_late_answer", "5 rematch", game=True, suites=("game",),
          desc="one player clicks Rematch at once, the other only after the lag check came in (8 s): the first one's "
               "bar must not offer Rematch again meanwhile, and the rematch starts")
def rematch_late_answer(ctx):
    game_server(ctx)
    a = ctx.player("E2E Gil")
    b = ctx.player("E2E Hana")
    login(ctx, a)
    login(ctx, b)
    mid = queue_match(ctx, a, b, "quick")
    wait_fight(ctx, mid, (a, b))
    wait_results(ctx, mid, (a, b))
    match_row(ctx, mid, (a, b), "confirmed", "match 1")
    ctx.wait(lambda: a.bar_button("Rematch") is not None, 15, f"{a.name}: Rematch button")
    t = time.time()
    a.click("Rematch")
    seen = []

    def watch():
        if a.bar_button("Rematch") is not None:
            seen.append(round(time.time() - t, 1))
        return False
    ctx.wait(watch, 8)
    lag = a.matches[mid].get("lag")
    ctx.note(f"lag check: {(lag or {}).get('text')}")
    ctx.check("after Rematch was clicked the bar does not offer Rematch again (it waits for the opponent)",
              not seen, f"the Rematch button was back {len(seen)} poll(s), first {seen[0] if seen else '-'} s after the "
              f"click (lag check {'arrived' if lag else 'not seen'})")
    ctx.wait(lambda: b.bar_button("Rematch") is not None, 10, f"{b.name}: Rematch button")
    t2 = time.time()
    b.click("Rematch")
    mid2 = found_both(ctx, a, b, t2)
    started_both(ctx, a, b, mid2)
    wait_fight(ctx, mid2, (a, b))
    wait_results(ctx, mid2, (a, b))
    match_row(ctx, mid2, (a, b), "confirmed", "the late-answered rematch")


@scenario("rematch_chain", "5 rematch", game=True, suites=("game",),
          desc="rematch after rematch: 1 match + 5 rematches in the running games")
def rematch_chain(ctx):
    game_server(ctx)
    a = ctx.player("E2E Yara", char="steve")
    b = ctx.player("E2E Zed", char="hwoarang")
    login(ctx, a)
    login(ctx, b)
    a.set_char("steve")
    b.set_char("hwoarang")
    mid = queue_match(ctx, a, b, "quick")
    pids = None
    for k in range(6):
        if k:
            mid = rematch(ctx, a, b)
            ctx.check(f"rematch {k}: same game processes, same session", a.matches[mid].get("cont") and
                      [g.proc.pid for g in (a.game(), b.game())] == pids)
        wait_fight(ctx, mid, (a, b), timeout=120)
        if pids is None:
            pids = [g.proc.pid for g in (a.game(), b.game())]
        wait_results(ctx, mid, (a, b))
        row = match_row(ctx, mid, (a, b), "confirmed", "first match" if not k else f"rematch {k}")
        fps_check(ctx, row, (a, b))


# ============================================================================== 6. netcode
NET_ROLLBACK = [
    # label, rtt, jitter, loss, input delay setting (both), relay, expected rollback input delay
    ("rollback RTT 20, delay Auto", 20, 0, 0, "auto", False, 1),
    ("rollback RTT 80, delay Auto", 80, 0, 0, "auto", False, 2),
    ("rollback RTT 150, delay Auto", 150, 0, 0, "auto", False, 2),
    ("rollback RTT 250, delay Auto", 250, 0, 0, "auto", False, 2),
    ("rollback RTT 80, delay 0", 80, 0, 0, "0", False, 0),
    ("rollback RTT 80, delay 1", 80, 0, 0, "1", False, 1),
    ("rollback RTT 80, delay 2", 80, 0, 0, "2", False, 2),
    ("rollback RTT 80, 2% loss", 80, 0, 2, "auto", False, 2),
    ("rollback RTT 80, 10% loss", 80, 0, 10, "auto", False, 2),
    ("rollback RTT 80, jitter +-20 ms", 80, 20, 0, "auto", False, 2),
    ("rollback relay path", 0, 0, 0, "auto", True, 1),
]
NET_LOCKSTEP = [
    ("lockstep RTT 20", 20, 0, 0, "auto", False, None),
    ("lockstep RTT 150", 150, 0, 0, "auto", False, None),
    ("lockstep RTT 80, 10% loss, jitter +-15 ms", 80, 15, 10, "auto", False, None),
    ("lockstep relay path", 0, 0, 0, "auto", True, None),
]


def net_case(ctx, a, b, label, rtt, jitter, loss, delay, relay, expect, mode="rollback"):
    from t5lobby import proto
    ctx.shaper.set(rtt, jitter, loss, on=not relay)
    stats0 = ctx.shaper.stats()
    for p in (a, b):
        p.app.settings["input_delay"] = delay
        p.tab.driver.input_delay = delay
        p.client.block_direct = relay
    mid = queue_match(ctx, a, b, "quick")
    path = a.matches[mid].get("path")
    ctx.check(f"{label}: path", path == "relay" if relay else path in ("lan", "direct"), path)
    if not wait_fight(ctx, mid, (a, b), timeout=150):
        raise Abort("no fight")
    wait_results(ctx, mid, (a, b))
    row = match_row(ctx, mid, (a, b), "confirmed", label)
    fps_check(ctx, row, (a, b), floor=45.0)
    host, join = (a, b) if a.matches[mid].get("slot") == 0 else (b, a)
    rh, rj = row[host.name], row[join.name]
    ctx.check(f"{label}: netcode {mode} on both", rh["mode"] == mode and rj["mode"] == mode, f"{rh['mode']}/{rj['mode']}")
    if mode == "rollback" and expect is not None:
        ctx.check(f"{label}: rollback input delay {expect}", rh["pick"] == expect and rj["delay"] == expect,
                  f"host picked {rh['pick']} ({rh['pick_why']}), joiner runs {rj['delay']}")
    if mode == "lockstep":
        want = proto.suggest_delay(rtt, jitter) if not relay else None
        got = [(r or {}).get("connected") for r in (parse_segment(host.log_segment(mid)), parse_segment(join.log_segment(mid)))]
        ctx.note(f"{label}: lockstep delay host/joiner {got}, lobby-style delay for the shaped path {want}")
    ctx.note(f"{label}: proxy {ctx.shaper.stats(stats0)}")
    for p in (a, b):
        leave(ctx, p)
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 30, f"{label}: free for the next pairing")
    ctx.sleep(1.0)
    return row


@scenario("net_rollback", "6 netcode", game=True, suites=("game", "net"),
          desc="rollback: RTT 20/80/150/250 ms, input delay Auto/0/1/2, 2% and 10% loss, jitter, the relay path")
def net_rollback(ctx):
    if ctx.run.netcode == "lockstep":
        raise Skip("the rollback cases (this run is --netcode lockstep; net_lockstep covers it)")
    game_server(ctx)
    a = ctx.player("E2E Net1")
    b = ctx.player("E2E Net2")
    login(ctx, a)
    login(ctx, b)
    cases = NET_ROLLBACK if not ctx.run.short else NET_ROLLBACK[:2] + NET_ROLLBACK[-1:]
    for c in cases:
        try:
            net_case(ctx, a, b, *c)
        except Abort as e:
            ctx.check(f"{c[0]}: completed", False, str(e))
            for p in (a, b):
                leave(ctx, p)
            ctx.sleep(5)


@scenario("net_lockstep", "6 netcode", game=True, suites=("game", "net"),
          desc="lockstep (both T5_RB_MODE=off): RTT 20/150, loss with jitter, the relay path")
def net_lockstep(ctx):
    game_server(ctx)
    a = ctx.player("E2E Lock1", env={"T5_RB_MODE": "off"})
    b = ctx.player("E2E Lock2", env={"T5_RB_MODE": "off"})
    login(ctx, a)
    login(ctx, b)
    for c in (NET_LOCKSTEP if not ctx.run.short else NET_LOCKSTEP[:1]):
        try:
            net_case(ctx, a, b, *c, mode="lockstep")
        except Abort as e:
            ctx.check(f"{c[0]}: completed", False, str(e))
            for p in (a, b):
                leave(ctx, p)
            ctx.sleep(5)


NET_TRAINING = [
    # label, rtt, jitter, loss, input delay setting (both), relay, expected rollback input delay
    ("training RTT 80, 2% loss, jitter +-10 ms", 80, 10, 2, "auto", False, None),
    ("training RTT 20", 20, 0, 0, "auto", False, None),
]


def training_room_case(ctx, a, b, label, rtt, jitter, loss, delay, relay, _expect, mode="rollback", fights=2):
    """A training room (docs/ONLINE.md "Training rooms and the health handicap"): a creates it with the Create room
    window's Training box, b joins; a plays with 70 % health. Every fight ends when a player holds SELECT (the
    scripted give-up, every 2400 frames); the launchers go back to the select screen by themselves (no Rematch
    click). Each fight: lobby status "training" on both, the same winner and state hash in both games' result files,
    0 mismatching frames, the rules in both games' FIGHT START lines, a give-up in the logs."""
    ctx.shaper.set(rtt, jitter, loss, on=not relay)
    for p in (a, b):
        p.app.settings["input_delay"] = delay
        p.tab.driver.input_delay = delay
        p.client.block_direct = relay
    a.tab.life_var.set(a.tab.life_var.get().replace("100", "70"))
    a.tab.on_life()
    ctx.wait(lambda: a.client.life == 70, 10, f"{label}: the health handicap is set")
    since = time.time()
    a.press("room")
    w = getattr(a.tab.rooms_ui, "window", None)
    ctx.require(f"{label}: the Create room window", w is not None)
    ctx.check(f"{label}: the Training box is on offer", str(w.widgets["training"].cget("state")) != "disabled")
    w.vars["training"].set(1)
    w.create_button.invoke()
    ctx.wait(lambda: (a.me or {}).get("status") == "room", 10, f"{label}: Create room")
    ctx.wait(lambda: len(b.tab.tv_rooms.get_children()) == 1, 10, f"{label}: the room is listed")
    rid = b.tab.tv_rooms.get_children()[0]
    b.tab.tv_rooms.selection_set(rid)
    b.press("join")
    mid = found_both(ctx, a, b, since)
    fa = latest(a, "match_found", since)
    ctx.check(f"{label}: match_found says training and the health", fa.get("training") is True and
              (fa.get("life") or {}).get("you") == 70, f"{fa.get('training')}, {fa.get('life')}")
    accept(ctx, a, mid)
    accept(ctx, b, mid)
    if not started_both(ctx, a, b, mid):
        raise Abort("training match did not start")
    rows = []
    for k in range(fights):
        if k:
            t0 = time.time() - 30
            ok = ctx.wait(lambda: any(e.get("match") != mid and e.get("continue") for e in a.events_of("match_start", t0))
                          and any(e.get("match") != mid for e in b.events_of("match_start", t0)), 60,
                          f"{label}: the next training fight starts by itself")
            if not ok:
                raise Abort("no next training fight")
            mid = [e for e in a.events_of("match_start", t0) if e.get("match") != mid][-1]["match"]
        start = a.matches.get(mid, {})
        ctx.check(f"{label} fight {k + 1}: match_start fight has training, one round and the health",
                  (start.get("fight") or {}).get("training") is True and (start.get("fight") or {}).get("rounds") == 1
                  and 70 in ((start.get("fight") or {}).get("life") or []), str(start.get("fight")))
        if not wait_fight(ctx, mid, (a, b), timeout=180):
            raise Abort("no fight")
        wait_results(ctx, mid, (a, b), timeout=400)
        row = match_row(ctx, mid, (a, b), "training", f"{label} fight {k + 1}")
        for p in (a, b):
            seg = p.log_segment(mid)
            ctx.check(f"{label} fight {k + 1}: {p.name}'s game fought with the rules",
                      any("FIGHT START" in ln and "training (endless health" in ln and "70 %" in ln for ln in seg),
                      "no FIGHT START line with the rules")
            ctx.check(f"{label} fight {k + 1}: {p.name}'s game saw the give-up",
                      any("held SELECT for" in ln and "gives up" in ln for ln in seg), "no give-up line")
            row[p.name]["refills"] = [ln.split("training: ", 1)[1] for ln in seg if "training: health refilled" in ln][-1:]
        ctx.check(f"{label} fight {k + 1}: netcode {mode} on both",
                  row[a.name]["mode"] == mode and row[b.name]["mode"] == mode,
                  f"{row[a.name]['mode']}/{row[b.name]['mode']}")
        rows.append(row)
    ctx.note(f"{label}: proxy {ctx.shaper.stats()}")
    for p in (b, a):            # Leave room -- in a training room also during its (next) fight: leave any time
        ctx.wait(lambda: p.action_on("leave"), 30, f"{label}: {p.name}'s Leave room is on")
        p.press("leave")
        ctx.wait(lambda: (p.me or {}).get("status") == "idle", 20, f"{label}: {p.name} left the room")
    res = latest(a, "match_result", 0.0) or {}
    ctx.check(f"{label}: the fight going on when Bob's side left ended without a result", res.get("status") ==
              "training" and res.get("reason") in ("left", None), f"{res.get('status')} ({res.get('reason')})")
    a.tab.life_var.set(a.tab.life_var.get().replace("70", "100"))
    a.tab.on_life()
    ctx.sleep(2.0)
    return rows


@scenario("net_training", "6 netcode", game=True, suites=("game", "net"),
          desc="online training (1.1.5): a training room with endless health and a 70 % handicap, fights ended by a "
               "held SELECT, back to the select screen by themselves; rollback at RTT 80 with loss and jitter, and "
               "lockstep -- 0 mismatching frames, no result counted")
def net_training(ctx):
    game_server(ctx)
    for mode, env in (("rollback", {}), ("lockstep", {"T5_RB_MODE": "off"})):
        if ctx.run.netcode == "lockstep" and mode == "rollback":
            continue
        a = ctx.player(f"E2E Train{mode[0].upper()}1", env=env, tag=mode)
        b = ctx.player(f"E2E Train{mode[0].upper()}2", env=env, tag=mode)
        for i, p in enumerate((a, b)):
            p.give_up_every, p.give_up_at = 2400, 2400 + 1200 * i
        login(ctx, a)
        login(ctx, b)
        if not a.client.training_ok():
            raise Skip("this game build or server has no training rooms")
        cases = NET_TRAINING if mode == "rollback" else NET_TRAINING[1:]
        for c in cases:
            try:
                training_room_case(ctx, a, b, f"{mode} {c[0]}", *c[1:], mode=mode)
            except Abort as e:
                ctx.check(f"{mode} {c[0]}: completed", False, str(e))
                for p in (a, b):
                    if p.action_on("leave"):
                        p.press("leave")
                ctx.sleep(5)
        for p in (a, b):          # (the lockstep pair next: two games at a time on this PC)
            p.close()
            ctx.players.remove(p)


HANDICAP_MAX = {150: 0x00D98000, 120: 0x00AE0000, 110: 0x009F8000, 100: 0x00910000}   # 145.0 x percent, 16.16


def _handicap_pick(ctx, p, life):
    """The Online tab's health picker, as a player uses it (tk_rules.py)."""
    from t5lobby import tk_rules
    label = tk_rules.life_label(life)
    ctx.check(f"{p.name}: the health picker offers {label}",
              label in p.tab.life_cb.tk.splitlist(p.tab.life_cb.cget("values")), p.tab.life_cb.cget("values"))
    p.tab.life_var.set(label)
    p.tab.life_cb.event_generate("<<ComboboxSelected>>")
    ctx.wait(lambda: p.client.life == life, 10, f"{p.name}: health {life} % set")


def _handicap_match(ctx, a, b, mid, la, lb, label):
    """One casual match with A at la % and B at lb %: lobby, fight line, both games' set-up (the fighters' maximum
    health in the hashed fighter blocks), the HUD names, result counted, 0 mismatching frames."""
    for p, me, other in ((a, la, lb), (b, lb, la)):
        st = [e for e in p.events_of("match_start", 0.0) if e.get("match") == mid]
        fight = (st[-1].get("fight") if st else None) or {}
        slot = st[-1].get("slot") if st else None
        want = [me, other] if slot == 0 else [other, me]
        ctx.check(f"{label}: {p.name}'s match_start carries the health [P1, P2] = {want}",
                  fight.get("life") == want, str(fight.get("life")))
    if not wait_fight(ctx, mid, (a, b), timeout=180):
        raise Abort("no fight")
    wait_results(ctx, mid, (a, b), timeout=400)
    row = match_row(ctx, mid, (a, b), "confirmed", label)
    a_slot = a.matches.get(mid, {}).get("slot")
    life = [la, lb] if a_slot == 0 else [lb, la]
    for p in (a, b):
        seg = p.log_segment(mid)
        fs = [ln for ln in seg if "FIGHT START" in ln and mid in ln]
        ctx.check(f"{label}: {p.name}'s game fought with health P1 {life[0]} % / P2 {life[1]} %",
                  any(f"health P1 {life[0]} % / P2 {life[1]} % (handicap words {life[0]} / {life[1]})" in ln for ln in fs),
                  (fs or ["no FIGHT START line"])[-1][-200:])
        # the game's own set-up: the fighters' maximum health (T5_DF_WATCH on +0x6C0 of both fighter blocks)
        for side, addr in ((0, "0x100906F0"), (1, "0x10090FC0")):
            want = HANDICAP_MAX.get(life[side])
            got = [ln.rsplit("-> ", 1)[1].strip() for ln in seg if f"[{addr}]" in ln and "-> " in ln]
            ctx.check(f"{label}: {p.name}'s game: P{side + 1}'s maximum health is {life[side]} % of 145.0",
                      want is not None and f"0x{want:08X}" in got, f"{got[-4:]} (want 0x{want or 0:08X})")
        names = [ln for ln in seg if "HUD" in ln and "%" in ln]
        ctx.note(f"{label}: {p.name}: {(names or ['no HUD line'])[-1][-160:]}")
    ctx.check(f"{label}: the result counts (not a training or void match)", row.get("status") == "confirmed",
              row.get("status"))
    ctx.note(f"{label}: match card {a.tab.match_var.get()!r}")
    return row


@scenario("net_handicap150", "6 netcode", game=True, suites=("game", "net"),
          desc="1.1.7 health handicap above 100 % (a player request: 'my friends and I like to play at 120 %'): a "
               "quick match with A at 150 % and B at 100 %, fought to the KO; then A at 120 % and B at 110 % in the "
               "rematch; both games build the fighters with those maximums (217.5 / 145.0, 174.0 / 159.5), the "
               "result counts, 0 mismatching frames (rollback, RTT 80 with 2 % loss); pictures of the bars")
def net_handicap150(ctx):
    if "handicap150" not in features():
        raise Skip("this tree has no health handicap above 100 % (handicap-117)")
    ctx.own_always_left = True      # sets (and checks) its own casual / Quick sides: run.py's E2E_ALWAYS_LEFT=1 stays out
    game_server(ctx)
    shots = os.path.join(ctx.dir, "shots_A")
    os.makedirs(shots, exist_ok=True)
    watch = {"T5_DF_WATCH": "100906F0,10090FC0"}
    a = ctx.player("E2E Hc150A", char="kazuya",
                   env=dict(watch, LD_SURF_DUMP=shots, LD_SURF_DUMP_GATE=os.path.join(shots, "gate.txt"),
                            T5_DF_SHOT="++420,++1200,++2000"))
    b = ctx.player("E2E Hc150B", char="heihachi", env=watch)
    login(ctx, a)
    login(ctx, b)
    if not (a.client.handicap_ok() and a.client.life_max() == 150 and b.client.life_max() == 150):
        raise Skip("this game build or server has no health handicap above 100 %")
    ctx.shaper.set(80, 10, 2, on=True)
    _handicap_pick(ctx, a, 150)
    mid = queue_match(ctx, a, b, "quick")
    fa = latest(a, "match_found", 0.0) or {}
    ctx.check("match_found shows A's 150 % to A", (fa.get("life") or {}) == {"you": 150, "opponent": 100}, fa.get("life"))
    rows = [_handicap_match(ctx, a, b, mid, 150, 100, "A 150 % / B 100 %")]
    # the players change their health between two fights: the rematch takes the new values
    _handicap_pick(ctx, a, 120)
    _handicap_pick(ctx, b, 110)
    mid2 = rematch(ctx, a, b)
    rows.append(_handicap_match(ctx, a, b, mid2, 120, 110, "rematch: A 120 % / B 110 %"))
    for p in (a, b):
        leave(ctx, p)
    for p in (a, b):
        _handicap_pick(ctx, p, 100)
    ctx.note(f"pictures of A's game (T5_DF_SHOT): {shots}")
    ctx.note(f"proxy {ctx.shaper.stats()}")
    return rows


@scenario("net_internal_res", "6 netcode", game=True, suites=("game", "net"),
          desc="different internal resolutions on the two PCs (4K against Lowest, the launcher's setting): a match and "
               "a rematch stay in sync")
def net_internal_res(ctx):
    import core
    if "internal_res" not in core.DEFAULTS:
        raise Skip("this launcher has no 'Internal resolution' setting (internal-res is not merged)")
    game_server(ctx)
    a = ctx.player("E2E Res4K", char="lili")
    b = ctx.player("E2E ResLow", char="dragunov")
    a.app.settings["internal_res"] = "4k"
    b.app.settings["internal_res"] = "lowest"
    # since igpu-114 a step counts only when the player chose it (else Auto on integrated graphics, Native elsewhere)
    a.app.settings["internal_res_set"] = True
    b.app.settings["internal_res_set"] = True
    login(ctx, a)
    login(ctx, b)
    a.set_char("lili")
    b.set_char("dragunov")
    mid = queue_match(ctx, a, b, "quick")
    for label, (p, want) in (("4K side", (a, "4k")), ("Lowest side", (b, "lowest"))):
        ctx.wait(lambda p=p: p.game() is not None and p.game().log_path, 20)
        ok = ctx.wait(lambda p=p, want=want: log_line(p, r"\[display\] internal resolution " + want), 60,
                      f"{label}: the game runs at internal resolution {want}")
        if ok:
            ctx.note(f"{label}: {log_line(p, r'\[display\] internal resolution')}")
    row = _play(ctx, a, b, mid, "match 1 (4K vs Lowest)")
    fps_check(ctx, row, (a, b))
    mid = rematch(ctx, a, b)
    row = _play(ctx, a, b, mid, "rematch (4K vs Lowest)")
    fps_check(ctx, row, (a, b))


def log_line(p, pattern):
    """The first line of p's current game log matching `pattern`, or None."""
    import re as _re
    g = p.game()
    if g is None or not g.log_path:
        return None
    rx = _re.compile(pattern, _re.I)
    try:
        with open(g.log_path, encoding="utf-8", errors="replace") as f:
            for ln in f:
                if rx.search(ln):
                    return ln.strip()
    except OSError:
        pass
    return None


@scenario("net_mixed_fallback", "6 netcode", game=True, suites=("game", "net"),
          desc="one game without rollback (T5_RB_MODE=off): both fall back to lockstep, in sync")
def net_mixed_fallback(ctx):
    if ctx.run.netcode == "lockstep":
        raise Skip("needs one rollback game (this run is --netcode lockstep)")
    game_server(ctx)
    a = ctx.player("E2E Mix1")
    b = ctx.player("E2E Mix2", env={"T5_RB_MODE": "off"})
    login(ctx, a)
    login(ctx, b)
    net_case(ctx, a, b, "mixed: one side lockstep only, RTT 40", 40, 0, 0, "auto", False, None, mode="lockstep")


# ------------------------------------------------------------------ relayed vs direct at the same network (1.1.4)
# (round trip ms, jitter +- ms, loss %) of the whole path; E2E_SMOOTH_CASES="60/0/0,120/8/2" picks others,
# E2E_SMOOTH_PATHS="relay" (or "direct") only one path, "relay-old" the relay with the launcher's bridge forwarding on
# its event loop (T5_RELAY_PUMP=0, 1.1.3's way: interleaved before/after in one run); E2E_SMOOTH_CPUS=N: a busy PC -- the launchers (this runner) and
# both games on the last N processors only (the lobby server and the relay node, other machines, stay off them)
SMOOTH_CASES = [(60, 0, 0), (60, 8, 2), (120, 0, 0), (120, 8, 2), (200, 0, 0), (200, 8, 2)]
RE_RB_WIN = re.compile(r"rbnet: (\d+) frames in ([0-9.]+) s \([0-9.]+ fps\), (\d+) rollbacks \((\d+) frames re-simulated, "
                       r"max depth (\d+), depth histogram((?: \d+:\d+)+| -)\).*?(\d+) stalls \(([0-9.]+) ms, ([0-9.]+) ms of them "
                       r"in lockstep windows\), (\d+) frames ran on predicted input, (\d+) time-sync sleeps \(([0-9.]+) ms\), "
                       r"avg advantage ([-0-9.]+)")
RE_RB_FT = re.compile(r"rbnet: frame times \(displayed frames\) this window p50 ([0-9.]+) ms p99 ([0-9.]+) ms")
RE_LS_SPEED = re.compile(r"\[netplay\] speed: ([\d.]+) fps, this PC ([\d.]+) fps without the waits for the peer "
                         r"\(waited ([\d.]+) s of ([\d.]+) s\)")
RE_RB_RTT = re.compile(r"auto: round trip (\d+) ms")


def smooth_stats(lines):
    """How smooth one game's match was, from its part of the log: the rollback loop's 300-frame windows
    (rollbacks, depth, stalls outside the lockstep windows, time-sync sleeps, fps, p99 frame time) or, in
    lockstep, the 600-frame speed lines (fps, time waited for the peer)."""
    st = {"frames": 0, "secs": 0.0, "rollbacks": 0, "resim": 0, "hist": {}, "stalls": 0, "stall_ms": 0.0,
          "lock_ms": 0.0, "predicted": 0, "sleeps": 0, "sleep_ms": 0.0, "win_fps": [], "win_p99": [],
          "ls_frames_s": 0.0, "ls_wait_s": 0.0, "ls_fps": [], "rtt_game": None}
    for ln in lines:
        m = RE_RB_WIN.search(ln)
        if m:
            g = m.groups()
            st["frames"] += int(g[0])
            st["secs"] += float(g[1])
            st["rollbacks"] += int(g[2])
            st["resim"] += int(g[3])
            for part in g[5].split():
                if ":" in part:
                    d, n = part.split(":")
                    st["hist"][int(d)] = st["hist"].get(int(d), 0) + int(n)
            st["stalls"] += int(g[6])
            st["stall_ms"] += float(g[7])
            st["lock_ms"] += float(g[8])
            st["predicted"] += int(g[9])
            st["sleeps"] += int(g[10])
            st["sleep_ms"] += float(g[11])
            if float(g[1]) > 0:
                st["win_fps"].append(int(g[0]) / float(g[1]))
            continue
        m = RE_RB_FT.search(ln)
        if m:
            st["win_p99"].append(float(m.group(2)))
            continue
        m = RE_LS_SPEED.search(ln)
        if m:
            st["ls_fps"].append(float(m.group(1)))
            st["ls_wait_s"] += float(m.group(3))
            st["ls_frames_s"] += float(m.group(4))
            continue
        m = RE_RB_RTT.search(ln)
        if m and st["rtt_game"] is None:
            st["rtt_game"] = int(m.group(1))
    n = sum(st["hist"].values())
    p95 = None
    if n:
        acc = 0
        for d in sorted(st["hist"]):
            acc += st["hist"][d]
            if acc >= 0.95 * n:
                p95 = d
                break
    st["rb_per_s"] = round(st["rollbacks"] / st["secs"], 2) if st["secs"] else None
    st["depth_mean"] = round(st["resim"] / st["rollbacks"], 2) if st["rollbacks"] else 0.0
    st["depth_p95"] = p95 or 0
    st["fps"] = round(st["frames"] / st["secs"], 1) if st["secs"] else (
        round(sum(st["ls_fps"]) / len(st["ls_fps"]), 1) if st["ls_fps"] else None)
    st["stall_ms_play"] = round(st["stall_ms"] - st["lock_ms"], 1)
    st["p99_med"] = sorted(st["win_p99"])[len(st["win_p99"]) // 2] if st["win_p99"] else None
    st["ls_wait_pct"] = round(100.0 * st["ls_wait_s"] / st["ls_frames_s"], 1) if st["ls_frames_s"] else None
    return st


def _smooth_cases():
    spec = os.environ.get("E2E_SMOOTH_CASES", "").strip()
    cases = [tuple(float(x) for x in c.split("/")) for c in spec.split(",") if c] if spec else SMOOTH_CASES
    paths = [p for p in os.environ.get("E2E_SMOOTH_PATHS", "direct,relay").split(",") if p in ("direct", "relay",
                                                                                                  "relay-old")]
    return cases, paths


@scenario("net_relay_smooth", "6 netcode", game=True, suites=("net",),
          desc="relayed vs direct at the same emulated network (round trip, jitter, loss of the whole path; relayed: "
               "two legs through a regional relay node): rollbacks/s, rollback depth, stalls, time-sync sleeps, fps; "
               "every match in sync (relay-smooth, 1.1.4; E2E_SMOOTH_CASES / E2E_SMOOTH_PATHS)")
def net_relay_smooth(ctx):
    from e2e_harness import LegShaper, RelayNodes
    try:
        import t5lobby.relayctl  # noqa: F401
    except ImportError:
        raise Skip("no regional relays in this tree")
    leg = LegShaper()
    # the lobby server's own relay far away (never chosen); "usc" is the node both play through, its legs shaped
    ctx.relays = RelayNodes(ctx, {"main": (400, 400), "usc": (0, 0)}, shaped={"usc": leg})
    game_server(ctx, **ctx.relays.server_env())
    if not ctx.wait(lambda: all(ctx.relays.alive().get(r) for r in ctx.relays.nodes), 25, "relay node up"):
        raise Abort("relay node not up")
    from e2e_harness import pin_process
    cpus = int(os.environ.get("E2E_SMOOTH_CPUS", "0") or 0)
    if cpus:
        ctx.note(f"busy PC: launchers and games on processors {hex(pin_process(cpus))}")
    try:
        _relay_smooth_cases(ctx, leg)
    finally:
        if cpus:
            pin_process(0)


def _relay_smooth_cases(ctx, leg):
    a = ctx.player("E2E Smooth1")
    b = ctx.player("E2E Smooth2")
    _routed(ctx, a, 0)
    _routed(ctx, b, 1)
    login(ctx, a)
    login(ctx, b)
    ctx.wait(lambda: all(len(p.client.relay_rtts or {}) >= 2 for p in (a, b)), 45, "both measured both relays",
             fail=False)
    cases, paths = _smooth_cases()
    rows = []
    for rtt, jitter, loss in cases:
        for path in paths:
            label = f"{path} RTT {rtt:g}, jitter +-{jitter:g}, loss {loss:g}%"
            relay = path.startswith("relay")
            if path == "relay-old":
                os.environ["T5_RELAY_PUMP"] = "0"         # (read by the bridge when it opens: in this process)
            else:
                os.environ.pop("T5_RELAY_PUMP", None)
            ctx.shaper.set(rtt, jitter, loss, on=not relay)
            leg.set_total(rtt, jitter, loss)
            for p in (a, b):
                p.client.block_direct = relay
            try:
                mid = queue_match(ctx, a, b, "quick")
                evs = [_start_ev(p, mid) for p in (a, b)]
                ctx.check(f"{label}: path", all(e.get("path") == "relay" for e in evs) if relay else
                          all(e.get("path") in ("lan", "direct") for e in evs), [e.get("path") for e in evs])
                if not wait_fight(ctx, mid, (a, b), timeout=150):
                    raise Abort("no fight")
                pumped = [getattr(getattr(p.client, "_bridge", None), "pump", None) is not None for p in (a, b)]
                wait_results(ctx, mid, (a, b))
                row = match_row(ctx, mid, (a, b), "confirmed", label)
                ups = [e for p in (a, b) for e in p.events_of("nat_upgrade", 0) if e.get("match") == mid]
                if relay:
                    ctx.check(f"{label}: stayed on the relay", not ups, f"{len(ups)} switches")
                host, join = (a, b) if a.matches[mid].get("slot") == 0 else (b, a)
                out = {"case": [rtt, jitter, loss], "path": path, "match": mid, "netcode": ctx.run.netcode,
                       "lobby_rtt": evs[0].get("rtt_ms"), "lobby_jitter": evs[0].get("jitter_ms"),
                       "lobby_delay": evs[0].get("delay"), "rb_delay": row[host.name]["pick"],
                       "rb_why": row[host.name]["pick_why"], "ls_delay": None, "pump": pumped}
                for role, p in (("host", host), ("join", join)):
                    st = smooth_stats(p.log_segment(mid))
                    rf = row[p.name]["result_file"]
                    st["desync"] = rf.get("desync")
                    st["hash"] = rf.get("hash")
                    st["result_fps"] = rf.get("fps")
                    seg = parse_segment(p.log_segment(mid))
                    st["ls_delay"] = seg["ls_delay"] if seg["ls_delay"] is not None else (seg["connected"] or (0, 0, None))[2]
                    out[role] = st
                ctx.note(f"{label}: " + json.dumps({k: (v if k not in ("host", "join") else
                                                        {x: v[x] for x in ("rb_per_s", "depth_mean", "depth_p95", "stalls",
                                                                           "stall_ms_play", "sleeps", "fps", "p99_med",
                                                                           "ls_wait_pct", "ls_delay", "rtt_game", "desync")})
                                                    for k, v in out.items()}))
                rows.append(out)
            except Abort as e:
                ctx.check(f"{label}: completed", False, str(e))
            for p in (a, b):
                p.client.block_direct = False
                leave(ctx, p)
            os.environ.pop("T5_RELAY_PUMP", None)
            ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 30, f"{label}: free for the next pairing")
            ctx.sleep(1.0)
    with open(os.path.join(ctx.dir, "smooth.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)
    ctx.note(f"numbers of every match: {os.path.join(ctx.dir, 'smooth.json')} (legs: {leg.stats})")


# ------------------------------------------------------------------ relay -> direct while the match runs (1.1.1)
def _relay_bridge():
    """nat.RelayBridge in this tree (nat-robust, 1.1.1), or None."""
    try:
        from t5lobby.nat import RelayBridge
        return RelayBridge
    except ImportError:
        return None


def _upgrades(p, mid, path="direct"):
    return [ts for ts, e in p.events if e.get("t") == "nat_upgrade" and e.get("match") == mid and e.get("path") == path]


def relay_upgrade_case(ctx, a, b, label, expect=True, real=True):
    """The punch phase fails (both launchers ignore the opponent's direct packets: block_direct), so the match
    starts on the lobby server's relay; then the direct path is opened again. Between two 1.1.1 launchers the
    relay bridge finds it in its first burst (the match's start + 35 s, the same server time on both) and both
    move the game's packets onto it while the match runs; the games keep talking to 127.0.0.1 and must not
    notice. expect=False: one side is a 1.1.0-style client (no nat2), so no bridge and the match stays on the
    relay to its end."""
    rb = _relay_bridge()
    ctx.shaper.set(0, 0, 0, on=False)
    for p in (a, b):
        p.client.block_direct = True
    since = time.time()
    mid = queue_match(ctx, a, b, "quick")
    started = max(a.matches[mid]["started"], b.matches[mid]["started"])
    for p in (a, b):
        p.client.block_direct = False                 # (the next match punches normally)
    paths = [p.matches[mid].get("path") for p in (a, b)]
    ctx.check(f"{label}: the match starts on the relay", paths == ["relay", "relay"], paths)
    bridges = [p.client._bridge for p in (a, b)]
    if expect:
        ctx.check(f"{label}: a relay bridge in both launchers", all(bridges), [type(x).__name__ for x in bridges])
        if not all(bridges):
            raise Abort("no relay bridge")
        peers = [tuple(getattr(getattr(p.tab.driver, "ticket", None), "peer", ()) or ()) for p in (a, b)]
        ctx.check(f"{label}: both games talk to their own launcher (127.0.0.1:<bridge port>)",
                  all(len(pr) == 2 and pr[0] == "127.0.0.1" and int(pr[1]) == br.port for pr, br in zip(peers, bridges)),
                  f"game peers {peers}, bridge ports {[br.port for br in bridges]}")
        for br in bridges:
            br.gs.block_direct = False                # the direct path opens: only the punch phase was blocked
        ctx.note(f"{label}: punch phase blocked -> relay; direct path opened {time.time() - started:.1f} s after "
                 f"match_start; first burst due at +{rb.FIRST_BURST:.0f} s")
    else:
        ctx.check(f"{label}: no relay bridge (a 1.1.0 client on one side)", not any(bridges),
                  [type(x).__name__ for x in bridges])
    if real and not wait_fight(ctx, mid, (a, b), timeout=150):
        raise Abort("no fight")
    up = None
    if expect:
        deadline = started + rb.FIRST_BURST + rb.BURST + 15.0
        ok = ctx.wait(lambda: _upgrades(a, mid) and _upgrades(b, mid), max(5.0, deadline - time.time()),
                      f"{label}: both launchers moved the match onto the direct path (nat_upgrade)")
        if ok:
            up = [_upgrades(p, mid)[0] for p in (a, b)]
            ctx.note(f"{label}: switched {up[0] - started:.1f} s / {up[1] - started:.1f} s after match_start")
            s0 = [dict(br.stats) for br in bridges]
            ctx.sleep(5.0)
            s1 = [dict(br.stats) for br in bridges]
            for p, br, x0, x1 in zip((a, b), bridges, s0, s1):
                d_in, r_in = x1["direct_in"] - x0["direct_in"], x1["relay_in"] - x0["relay_in"]
                ctx.check(f"{label}: {p.name}: the opponent's packets now come straight from its PC",
                          br.path == "direct" and d_in >= 20 and r_in <= d_in // 10,
                          f"in the 5 s after the switch: {d_in} direct, {r_in} through the relay, "
                          f"{x1['from_game'] - x0['from_game']} sent by this game; bridge path {br.path}")
            ctx.check(f"{label}: the Online tab says so on both PCs",
                      a.saw_status("Direct connection found", since) and b.saw_status("Direct connection found", since),
                      f"{a.status_text()!r} / {b.status_text()!r}")
            ctx.check(f"{label}: the lobby server logged both switches",
                      server_says(ctx, rf"match {mid}: side 0 left the relay for the direct path") and
                      server_says(ctx, rf"match {mid}: side 1 left the relay for the direct path"))
    wait_results(ctx, mid, (a, b))
    t_res = min(p.matches[mid].get("result") or 1e18 for p in (a, b))
    if expect and up:
        if real:
            fight = max(p.matches[mid].get("fight_at") or 0 for p in (a, b))
            ctx.check(f"{label}: the switch came while the fight ran", fight < min(up) and max(up) < t_res,
                      f"FIGHT START +{fight - started:.1f} s, switch +{min(up) - started:.1f}/{max(up) - started:.1f} s,"
                      f" result +{t_res - started:.1f} s")
        else:
            ctx.check(f"{label}: the switch came while the match ran", max(up) < t_res,
                      f"switch +{max(up) - started:.1f} s, result +{t_res - started:.1f} s")
        back = [ts for p in (a, b) for ts in _upgrades(p, mid, "relay") if ts < t_res]
        ctx.check(f"{label}: on the direct path to the end (no fall back to the relay)", not back,
                  f"{len(back)} switches back")
        ctx.note(f"{label}: bridge counters {[dict(br.stats) for br in bridges]}")
    elif not expect:
        ctx.check(f"{label}: no switch: the match stays on the relay", not _upgrades(a, mid) and not _upgrades(b, mid))
    if real:
        row = match_row(ctx, mid, (a, b), "confirmed", label)
        fps_check(ctx, row, (a, b))
        mode = ctx.run.netcode
        ctx.check(f"{label}: netcode {mode} on both", row[a.name]["mode"] == mode and row[b.name]["mode"] == mode,
                  f"{row[a.name]['mode']}/{row[b.name]['mode']}")
        for p in (a, b):
            ctx.check(f"{label}: {p.name}'s game kept one peer address (it never had to follow one)",
                      not log_has(p, r"the peer's address changed", mid))
    else:
        st = [p.matches[mid].get("status") for p in (a, b)]
        ctx.check(f"{label}: lobby result confirmed", st == ["confirmed", "confirmed"], st)
        rf = [p.result_file(mid) or {} for p in (a, b)]
        ctx.check(f"{label}: both stub games: same winner, 0 mismatching frames",
                  rf[0].get("winner") == rf[1].get("winner") and not rf[0].get("desync") and not rf[1].get("desync"),
                  f"winner {rf[0].get('winner')}/{rf[1].get('winner')}, desync {rf[0].get('desync')}/{rf[1].get('desync')}")
        for p in (a, b):
            ctx.check(f"{label}: {p.name}'s stub game never lost its peer",
                      not log_has(p, r"no input from the peer|peer lost|DESYNC", mid))
    for p in (a, b):
        leave(ctx, p)
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 30, f"{label}: free for the next pairing")
    ctx.sleep(1.0)
    return mid


@scenario("net_relay_upgrade", "6 netcode", game=True, suites=("game", "net"),
          desc="1.1.1 relay bridge: the punch fails, the match starts on the relay, the direct path opens; both "
               "launchers move the fight onto it at the match's start + 35 s, the games stay in sync")
def net_relay_upgrade(ctx):
    if _relay_bridge() is None:
        raise Skip("no relay bridge in this tree (nat-robust, 1.1.1)")
    game_server(ctx, T5L_ROUNDS=max(2, ctx.run.rounds))     # a fight still running 35-40 s after match_start
    a = ctx.player("E2E Up1")
    b = ctx.player("E2E Up2")
    login(ctx, a)
    login(ctx, b)
    relay_upgrade_case(ctx, a, b, "relay -> direct")


@scenario("relay_upgrade_stub", "6 netcode", suites=("lobby", "net"),
          desc="1.1.1 relay bridge with stub games: relay -> direct during a ~65 s match; against a 1.1.0-style "
               "client (no nat2) no bridge and the match stays on the relay")
def relay_upgrade_stub(ctx):
    if _relay_bridge() is None:
        raise Skip("no relay bridge in this tree (nat-robust, 1.1.1)")
    stub_server(ctx)
    # T5_STUB_SECONDS counts frames (60 a second), but a stub frame waits for the peer's packet: ~17 frames a
    # second, so 18 "seconds" are about 65 s -- the first burst (+35 s) falls into the match
    a = ctx.player("E2E Ups1", kind="stub", env={"T5_STUB_SECONDS": 18})
    b = ctx.player("E2E Ups2", kind="stub", env={"T5_STUB_SECONDS": 18})
    login(ctx, a)
    login(ctx, b)
    relay_upgrade_case(ctx, a, b, "stub: relay -> direct", real=False)
    c = ctx.player("E2E Old110", kind="stub", env={"T5_STUB_SECONDS": 18})
    ctx.no_nat2.add(c.name)
    login(ctx, c)
    ctx.check("the 1.1.0-style client logged in without nat2", c.client is not None and not c.client.nat2)
    relay_upgrade_case(ctx, c, b, "stub: 1.1.0 client on the relay", expect=False, real=False)


# ------------------------------------------------------------------ the firewall blocks the game (1.1.3)
# Windows Firewall emulated, never touched (T5_NET_TEST_INBOUND in the game, LobbyClient.test_inbound in the launcher;
# docs/NETPLAY.md "When Windows Firewall blocks the game"). "stateful" is what Windows does for a program it blocks
# (Cancel on its question): its own packets go out, only the replies get in. "block" lets nothing in but 127.0.0.1 --
# stricter than Windows (some third-party firewalls); the proxy then sits on 127.0.0.2 so the games' opponent is "not
# this PC". A punch blocked on both launchers (block_direct) stands in for two NATs no punch gets through
# (symmetric with random ports): the natsim matrix has the real NAT types (lobby/tools/natsim.py --fw-a/--fw-b).
FW_CASES = [
    # label, A (game, launcher), B (game, launcher), punch fails, proxy address, path the match must play on
    ("one side blocked", ("stateful", "stateful"), (None, None), False, "127.0.0.1", "direct"),
    ("both sides blocked", ("stateful", "stateful"), ("stateful", "stateful"), False, "127.0.0.1", "direct"),
    ("both blocked, no direct path (symmetric NATs)", ("stateful", "stateful"), ("stateful", "stateful"), True,
     "127.0.0.1", "relay"),
    ("one game blocked completely, no direct path", ("block", None), (None, None), True, "127.0.0.2", "relay"),
    ("one game blocked completely, direct path found", ("block", None), (None, None), False, "127.0.0.2",
     "fallback"),
]
RE_FW_EMULATED = r"TEST: inbound firewall emulated \((stateful|block)\)"
RE_FW_DROP = r"TEST: inbound firewall dropped"


def _fw_count(p, pattern):
    rx = re.compile(pattern)
    n = 0
    for g in p.games:
        try:
            with open(g.log_path, encoding="utf-8", errors="replace") as f:
                n += sum(1 for ln in f if rx.search(ln))
        except (OSError, TypeError):
            pass
    return n


def fw_case(ctx, a, b, label, fa, fb, punch_fails, ip, expect, real=True):
    """One match with the emulated firewall(s): it must play on `expect` ("direct", "relay", or "fallback": the
    direct path first, then -- the game hears nothing -- the relay), confirmed on both PCs, in sync, and never end
    with "could not be reached"."""
    ctx.shaper.set(0, 0, 0, on=True, ip=ip)
    a.set_firewall(*fa)
    b.set_firewall(*fb)
    for p in (a, b):
        p.client.block_direct = punch_fails
    since = time.time()
    emu0 = {p.name: _fw_count(p, RE_FW_EMULATED) for p in (a, b)}
    drop0 = {p.name: _fw_count(p, RE_FW_DROP) for p in (a, b)}
    t0 = time.time()
    mid = queue_match(ctx, a, b, "quick")
    first_path = a.matches[mid].get("path")
    if expect == "fallback":
        ctx.check(f"{label}: the lobby found the direct path", first_path in ("direct", "lan"), first_path)
        ok = ctx.wait(lambda: len(a.events_of("match_start", since)) >= 2 and len(b.events_of("match_start", since)) >= 2,
                      90, f"{label}: the match moves onto the relay (a second match_start on both PCs)")
        if not ok:
            for p in (a, b):
                ctx.note(f"{label}: {p.name}: statuses {[x for ts, x in p.statuses if ts >= since][-6:]}")
        path = a.events_of("match_start", since)[-1].get("path") if ok else first_path
        ctx.check(f"{label}: relay after the fallback", path == "relay", path)
        ctx.check(f"{label}: the launcher whose game heard nothing showed the firewall hint",
                  bool(a.tab.fw_hint_var.get()), repr(a.tab.fw_hint_var.get()))
    else:
        path = first_path
        ok = path == expect or (expect == "direct" and path == "lan")
        ctx.check(f"{label}: path {expect}", ok, path)
    if real:
        if not wait_fight(ctx, mid, (a, b), timeout=180):
            for p in (a, b):
                ctx.note(f"{label}: {p.name}: statuses {[x for ts, x in p.statuses if ts >= since][-8:]}")
            raise Abort("no fight")
        wait_results(ctx, mid, (a, b))
        row = match_row(ctx, mid, (a, b), "confirmed", label)
        fps_check(ctx, row, (a, b), floor=45.0)
    else:
        wait_results(ctx, mid, (a, b), timeout=120)
        st = [p.matches.get(mid, {}).get("status") for p in (a, b)]
        ctx.check(f"{label}: lobby result confirmed", st == ["confirmed", "confirmed"], st)
        rf = [p.result_file(mid) or {} for p in (a, b)]
        ctx.check(f"{label}: both stub games: same winner, 0 mismatching frames",
                  rf[0].get("winner") == rf[1].get("winner") and not rf[0].get("desync") and not rf[1].get("desync"),
                  f"winner {rf[0].get('winner')}/{rf[1].get('winner')}, desync {rf[0].get('desync')}/{rf[1].get('desync')}")
        row = {"match": mid, "label": label, "status": st[0], "path": path}
    secs = round(time.time() - t0, 1)
    for p, fw in ((a, fa), (b, fb)):
        if fw[0]:
            n = _fw_count(p, RE_FW_EMULATED) - emu0[p.name]
            ctx.check(f"{label}: {p.name}'s game ran with the emulated firewall ({fw[0]})", n >= 1, f"{n} session(s)")
        if fw[1]:
            ctx.check(f"{label}: {p.name}'s launcher ran with the emulated firewall ({fw[1]})",
                      getattr(p.client, "test_inbound", None) == fw[1], getattr(p.client, "test_inbound", None))
    drops = {p.name: _fw_count(p, RE_FW_DROP) - drop0[p.name] for p in (a, b)}
    for p in (a, b):
        ctx.check(f"{label}: {p.name} never saw \"could not be reached\"",
                  not p.saw_status(r"could not be reached", since), [x for ts, x in p.statuses if ts >= since][-3:])
    ctx.note(f"FWROW | {label} | A {fa} B {fb} | punch {'blocked' if punch_fails else 'ok'} | first path {first_path} "
             f"| played on {path} | {row.get('status')} | {secs} s from queue to result | game drop lines {drops}")
    ctx.matches.append(dict(row, firewall={"a": fa, "b": fb, "punch_fails": punch_fails, "played_on": path,
                                           "first_path": first_path, "seconds": secs, "drop_lines": drops}))
    for p in (a, b):
        p.set_firewall(None, None)
        p.client.block_direct = False
        leave(ctx, p)
    ctx.shaper.set(0, 0, 0, on=False)
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 60, f"{label}: free for the next pairing")
    ctx.sleep(1.0)
    return row


def _fw_cases(ctx, a, b, real):
    only = os.environ.get("E2E_FW_CASES")              # (a subset: "1,3,5")
    picked = [c for i, c in enumerate(FW_CASES, 1) if not only or str(i) in only.split(",")]
    for c in picked:
        try:
            fw_case(ctx, a, b, *c, real=real)
        except Abort as e:
            ctx.check(f"{c[0]}: completed", False, str(e))
            for p in (a, b):
                p.set_firewall(None, None)
                p.client.block_direct = False
                leave(ctx, p)
            ctx.shaper.set(0, 0, 0, on=False)
            ctx.sleep(5)


@scenario("net_firewall", "6 netcode", game=True, suites=("game", "net"),
          desc="Windows Firewall blocking the game (emulated, T5_NET_TEST_INBOUND): one side, both sides, both without a "
               "direct path (relay), a game blocked completely (relay bridge; the fallback when the direct path was found)")
def net_firewall(ctx):
    from t5lobby import nat as _nat
    if not hasattr(_nat, "InboundFilter"):
        raise Skip("no T5_NET_TEST_INBOUND in this tree (firewall-fallback, 1.1.3)")
    game_server(ctx)
    a = ctx.player("E2E FwA")
    b = ctx.player("E2E FwB")
    login(ctx, a)
    login(ctx, b)
    _fw_cases(ctx, a, b, real=True)


@scenario("firewall_stub", "6 netcode", suites=("lobby", "net"),
          desc="the net_firewall cases with stub games (the same emulated firewall in lobby/tools/stub_game.py)")
def firewall_stub(ctx):
    from t5lobby import nat as _nat
    if not hasattr(_nat, "InboundFilter"):
        raise Skip("no T5_NET_TEST_INBOUND in this tree (firewall-fallback, 1.1.3)")
    stub_server(ctx)
    a = ctx.player("E2E FwsA", kind="stub", env={"T5_STUB_SECONDS": 3})
    b = ctx.player("E2E FwsB", kind="stub", env={"T5_STUB_SECONDS": 3})
    login(ctx, a)
    login(ctx, b)
    _fw_cases(ctx, a, b, real=False)


# ------------------------------------------------------------------ rematches after the relay (1.1.5)
# Production 2026-10-21 (1.1.4): a firewall blocked one game, the fallback moved the match onto the relay, and every
# rematch of the session stayed there with freezes -- the firewall was fixed meanwhile. Now a rematch after the relay
# tries the direct path again (docs/NETPLAY.md "Rematches after the relay"); a second failure keeps the relay.
def _rr_play(ctx, a, b, mid, label, real):
    if real:
        if not wait_fight(ctx, mid, (a, b), timeout=180):
            raise Abort(f"{label}: no fight")
        wait_results(ctx, mid, (a, b))
        row = match_row(ctx, mid, (a, b), "confirmed", label)
    else:
        wait_results(ctx, mid, (a, b), timeout=120)
        st = [p.matches.get(mid, {}).get("status") for p in (a, b)]
        ctx.check(f"{label}: lobby result confirmed", st == ["confirmed", "confirmed"], st)
        row = {"match": mid, "label": label, "status": st[0], "path": a.matches.get(mid, {}).get("path")}
    ctx.matches.append(dict(row, cont=a.matches.get(mid, {}).get("cont"), keep=a.matches.get(mid, {}).get("keep")))
    return row


def _rr_rematch(ctx, a, b, label, keep, path, real):
    """Both click Rematch: a new connection (keep False) or the running games (keep True), on `path`. (A stub game
    ends with its match: its rematches are always new connections.)"""
    mid = rematch(ctx, a, b)
    m = a.matches.get(mid, {})
    keep = keep and real
    ctx.check(f"{label}: {'continues in the running games' if keep else 'a new connection (match_found keep false)'}",
              bool(m.get("keep")) == keep and bool(m.get("cont")) == keep, f"keep {m.get('keep')}, continue {m.get('cont')}")
    got = m.get("path")
    ctx.check(f"{label}: path {path}", got == path or (path == "direct" and got == "lan"), got)
    return mid


def _session_let_go(p):
    """The player's game took the "idle" its launcher sent when the set ended (1.1.5), or has no session to let go."""
    drv = p.tab.driver
    if drv is None or drv.mode != "persistent" or drv.ctl is None or not drv.game_running():
        return True
    st = drv.ctl.state() or {}
    try:
        return bool(drv.released) and int(st.get("seq") or 0) >= drv.ctl.seq
    except (TypeError, ValueError):
        return False


def _relay_rematch(ctx, a, b, real):
    # 1. the production case: the direct path is found, a game blocked completely hears nothing, the relay takes over
    ctx.shaper.set(0, 0, 0, on=True, ip="127.0.0.2")
    a.set_firewall("block", None)
    since = time.time()
    mid = queue_match(ctx, a, b, "quick")
    ctx.check("match 1: the lobby found the direct path", a.matches[mid].get("path") in ("direct", "lan"),
              a.matches[mid].get("path"))
    ctx.wait(lambda: len(a.events_of("match_start", since)) >= 2 and len(b.events_of("match_start", since)) >= 2, 90,
             "match 1 moves onto the relay (a second match_start on both PCs)")
    ctx.check("match 1: on the relay after the fallback", a.matches[mid].get("path") == "relay", a.matches[mid].get("path"))
    _rr_play(ctx, a, b, mid, "match 1 (the fallback's relay)", real)
    a.set_firewall(None, None)                         # the player fixed the firewall
    mid = _rr_rematch(ctx, a, b, "rematch 1 after the relay", keep=False, path="direct", real=real)
    _rr_play(ctx, a, b, mid, "rematch 1 (direct again)", real)
    mid = _rr_rematch(ctx, a, b, "rematch 2", keep=True, path="direct", real=real)
    _rr_play(ctx, a, b, mid, "rematch 2 (same session, direct)", real)
    for p in (a, b):
        leave(ctx, p)
    # (seen here with 1.1.4: after a rematch inside the session, with no next match, both persistent games kept the
    # session; the shaper's proxy closing below cut the way between them, they stood at the same frame waiting for each
    # other's input until the 20 s peer_timeout, and a match found meanwhile was not taken by one game in the control
    # channel's 10 s: its launcher went to process mode. 1.1.5: the set is over, so each launcher lets its game's
    # session go at once -- MatchDriver._set_over -- while the way is still open.)
    ctx.wait(lambda: _session_let_go(a) and _session_let_go(b), 30, "both games let the finished session go")
    ctx.shaper.set(0, 0, 0, on=False)
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 60, "free for the next pairing")
    ctx.sleep(1.0)
    # 2. no direct path at all (a punch blocked on both launchers): one more try, then the relay for the session
    for p in (a, b):
        p.client.block_direct = True
    try:
        mid = queue_match(ctx, a, b, "quick")
        ctx.check("match 4: relay from the start", a.matches[mid].get("path") == "relay", a.matches[mid].get("path"))
        _rr_play(ctx, a, b, mid, "match 4 (relay, no direct path)", real)
        mid = _rr_rematch(ctx, a, b, "rematch 4a: the direct path tried again, failed again", keep=False, path="relay",
                          real=real)
        _rr_play(ctx, a, b, mid, "rematch 4a (relay again)", real)
        mid = _rr_rematch(ctx, a, b, "rematch 4b: stays on the relay", keep=True, path="relay", real=real)
        _rr_play(ctx, a, b, mid, "rematch 4b (same session, relay)", real)
    finally:
        for p in (a, b):
            p.client.block_direct = False
            leave(ctx, p)


@scenario("net_relay_rematch", "6 netcode", game=True, suites=("game", "net"),
          desc="1.1.5: a rematch after the relay tries the direct path again (fallback -> firewall fixed -> rematch "
               "direct, next rematch in the same session); without a direct path one more try, then the relay stays")
def net_relay_rematch(ctx):
    from t5lobby import nat as _nat
    if not hasattr(_nat, "InboundFilter"):
        raise Skip("no T5_NET_TEST_INBOUND in this tree (firewall-fallback, 1.1.3)")
    game_server(ctx)
    a = ctx.player("E2E RrA")
    b = ctx.player("E2E RrB")
    login(ctx, a)
    login(ctx, b)
    _relay_rematch(ctx, a, b, real=True)


@scenario("relay_rematch_stub", "6 netcode", suites=("lobby", "net"),
          desc="net_relay_rematch with stub games")
def relay_rematch_stub(ctx):
    from t5lobby import nat as _nat
    if not hasattr(_nat, "InboundFilter"):
        raise Skip("no T5_NET_TEST_INBOUND in this tree (firewall-fallback, 1.1.3)")
    stub_server(ctx)
    a = ctx.player("E2E RrsA", kind="stub", env={"T5_STUB_SECONDS": 3})
    b = ctx.player("E2E RrsB", kind="stub", env={"T5_STUB_SECONDS": 3})
    login(ctx, a)
    login(ctx, b)
    _relay_rematch(ctx, a, b, real=False)


# ------------------------------------------------------------------ regional relays (1.1.1)
def _regional_world(ctx, real, rtt=None):
    """Lobby server with two regional relay nodes (RelayNodes: usw, usc) behind simulated round trips."""
    from e2e_harness import RelayNodes
    try:
        import t5lobby.relayctl  # noqa: F401
    except ImportError:
        raise Skip("no regional relays in this tree (regional-relays, 1.1.1)")
    ctx.relays = RelayNodes(ctx, rtt)
    (game_server if real else stub_server)(ctx, **ctx.relays.server_env())
    if not ctx.wait(lambda: all(ctx.relays.alive().get(r) for r in ctx.relays.nodes), 25,
                    f"relay nodes {sorted(ctx.relays.nodes)} up at the lobby server"):
        raise Abort("relay nodes not up")
    ctx.note(f"relays: {ctx.relays.json}; simulated round trips (ms, A/B) {ctx.relays.rtt}")


def _routed(ctx, p, index):
    ctx.relay_routes[p.name] = ctx.relays.routes(index)


def _start_ev(p, mid):
    for _ts, e in p.events:
        if e.get("t") == "match_start" and e.get("match") == mid:
            return e
    return {}


def _same_protocol(ctx, p):
    """Does player p's (older) lobby code speak this tree's netplay protocol (buildid.NETPLAY_VERSION)? From 1.1.3 on
    (protocol v4: costumes online) an older release computes another build id: the lobby never pairs it with a
    newer one -- like another build (version_lobby)."""
    import importlib
    from t5lobby import buildid
    mod = type(p.client).__module__.rsplit(".", 1)[0]
    try:
        old = importlib.import_module(mod + ".buildid").NETPLAY_VERSION
    except (ImportError, AttributeError):
        return True
    return old == buildid.NETPLAY_VERSION


def _never_paired(ctx, a, b, label, seconds=15):
    """Both search; an older protocol on one side: no match within `seconds`, then both cancel."""
    t = time.time()
    a.press("quick")
    ctx.sleep(0.3)
    b.press("quick")
    ctx.sleep(seconds)
    ctx.check(f"{label}: never paired (another netplay protocol = another build)",
              not latest(a, "match_found", t) and not latest(b, "match_found", t))
    for p in (a, b):
        try:
            p.press("cancel")
        except RuntimeError:
            pass
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 15, f"{label}: both can search again")


def regional_case(ctx, a, b, label, expect, expect_rtt, real=True):
    """The punch fails (block_direct, kept on: the relay bridge's bursts fail too, the match stays relayed), so the
    lobby needs a relay: the regional one with the smallest sum of both players' measured round trips (expect:
    its id; "main" = the lobby server's own relay, e.g. against a 1.1.0 client)."""
    names = ctx.relays.NAMES
    for p in (a, b):
        p.client.block_direct = True
    rtts = {p.name: dict(getattr(p.client, "relay_rtts", None) or {}) for p in (a, b)}
    ctx.note(f"{label}: measured relay round trips {rtts}")
    before = ctx.relays.packets()
    since = time.time()
    mid = queue_match(ctx, a, b, "quick")
    evs = [_start_ev(p, mid) for p in (a, b)]
    chosen = [(e.get("relay") or {}).get("id") or ("main" if e.get("path") == "relay" else e.get("path")) for e in evs]
    ctx.check(f"{label}: relayed through {expect} on both PCs", chosen == [expect, expect] and
              all(e.get("path") == "relay" for e in evs), f"{chosen}, paths {[e.get('path') for e in evs]}")
    rtt = evs[0].get("rtt_ms")
    ctx.check(f"{label}: the lobby's round trip of the path ~{expect_rtt} ms",
              rtt is not None and expect_rtt * 0.8 - 5 < rtt < expect_rtt * 1.35 + 15, f"{rtt} ms")
    want = (f"using the relay server {names[expect]}" if expect in names else "using the lobby server's relay")
    ctx.check(f"{label}: the Online tab names the relay", a.saw_status(re.escape(want), since) or
              (b.saw_status(re.escape(want), since)), f"wanted '{want}': {a.status_text()!r} / {b.status_text()!r}")
    if real:
        if not wait_fight(ctx, mid, (a, b), timeout=150):
            raise Abort("no fight")
    wait_results(ctx, mid, (a, b))
    after = ctx.relays.packets()
    moved = {k: (after[k] - before[k]) if after.get(k) is not None and before.get(k) is not None else None
             for k in after}
    others = {k: v for k, v in moved.items() if k != expect}
    # (a few packets elsewhere are the 1.1.1 client's round-trip pings to the other relays, not the games')
    ctx.check(f"{label}: {expect} carried the match alone",
              (moved.get(expect) or 0) >= 100 and all((v or 0) <= max(20, (moved.get(expect) or 0) // 50)
                                                      for v in others.values()),
              f"packets relayed during the match: {moved}")
    ups = [e for p in (a, b) for e in p.events_of("nat_upgrade", since) if e.get("match") == mid]
    ctx.check(f"{label}: stayed on the relay (no direct path: blocked)", not ups, f"{len(ups)} switches")
    if real:
        row = match_row(ctx, mid, (a, b), "confirmed", label)
        fps_check(ctx, row, (a, b))
        mode = ctx.run.netcode
        ctx.check(f"{label}: netcode {mode} on both", row[a.name]["mode"] == mode and row[b.name]["mode"] == mode,
                  f"{row[a.name]['mode']}/{row[b.name]['mode']}")
        if mode == "rollback":
            host, join = (a, b) if a.matches[mid].get("slot") == 0 else (b, a)
            ctx.note(f"{label}: rollback input delay host {row[host.name]['pick']} ({row[host.name]['pick_why']}), "
                     f"joiner {row[join.name]['delay']}")
    else:
        st = [p.matches[mid].get("status") for p in (a, b)]
        ctx.check(f"{label}: lobby result confirmed", st == ["confirmed", "confirmed"], st)
        rf = [p.result_file(mid) or {} for p in (a, b)]
        ctx.check(f"{label}: both stub games: same winner, 0 mismatching frames",
                  rf[0].get("winner") == rf[1].get("winner") and not rf[0].get("desync") and not rf[1].get("desync"),
                  f"winner {rf[0].get('winner')}/{rf[1].get('winner')}, desync {rf[0].get('desync')}/{rf[1].get('desync')}")
    for p in (a, b):
        p.client.block_direct = False
        leave(ctx, p)
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 30, f"{label}: free for the next pairing")
    ctx.sleep(1.0)
    return mid


def _relay_dead(ctx, rid):
    t0 = time.time()
    ctx.relays.stop(rid)
    ctx.wait(lambda: ctx.relays.alive().get(rid) is False, 30, f"the lobby server marks {rid} down (node stopped)")
    ctx.note(f"{rid} stopped: marked down after {time.time() - t0:.1f} s")


@scenario("relay_regional", "6 netcode", game=True, suites=("game", "net"),
          desc="regional relays (1.1.1): the punch fails, the lobby picks the relay node with the smallest RTT sum "
               "(usc 60+60 over usw 20+140 and its own 150+150), real games play through it in sync; usc stopped: "
               "the next match takes usw")
def relay_regional(ctx):
    _regional_world(ctx, real=True)
    a = ctx.player("E2E Reg1")
    b = ctx.player("E2E Reg2")
    _routed(ctx, a, 0)
    _routed(ctx, b, 1)
    login(ctx, a)
    login(ctx, b)
    ctx.wait(lambda: all(len(p.client.relay_rtts or {}) >= 2 for p in (a, b)), 20, "both measured both relays")
    regional_case(ctx, a, b, "regional relay usc", "usc", 120)
    _relay_dead(ctx, "usc")
    regional_case(ctx, a, b, "usc down: usw", "usw", 160)


@scenario("relay_old_client", "6 netcode", game=True, suites=("game", "net"),
          desc="the real 1.1.0 Online tab, client and match driver (git tag v1.1.0) against 1.1.1, the same game "
               "build, regional relays up: the 1.1.0 side cannot use them, the match takes the lobby's own relay")
def relay_old_client(ctx):
    _regional_world(ctx, real=True)
    a = ctx.player("E2E New111")
    b = ctx.player("E2E Old110", lobby="v1.1.0")
    _routed(ctx, a, 0)
    login(ctx, a)
    login(ctx, b)
    ctx.check("the 1.1.0 player runs the 1.1.0 lobby code", type(b.client).__module__.startswith("t5lobby_v110"),
              type(b.client).__module__)
    ctx.wait(lambda: len(a.client.relay_rtts or {}) >= 2, 20, "the 1.1.1 player measured both relays")
    if not _same_protocol(ctx, b):
        _never_paired(ctx, a, b, "1.1.0 + this release")
        return
    regional_case(ctx, a, b, "1.1.0 + 1.1.1: the lobby's own relay", "main", 150)


@scenario("relay_regional_stub", "6 netcode", suites=("lobby", "net"),
          desc="regional relays with stub games: usc by RTT sum, usw once usc is down, the lobby's own relay "
               "against the real 1.1.0 lobby code (git tag v1.1.0)")
def relay_regional_stub(ctx):
    _regional_world(ctx, real=False)
    a = ctx.player("E2E RegS1", kind="stub", env={"T5_STUB_SECONDS": 4})
    b = ctx.player("E2E RegS2", kind="stub", env={"T5_STUB_SECONDS": 4})
    _routed(ctx, a, 0)
    _routed(ctx, b, 1)
    login(ctx, a)
    login(ctx, b)
    ctx.wait(lambda: all(len(p.client.relay_rtts or {}) >= 2 for p in (a, b)), 20, "both measured both relays")
    regional_case(ctx, a, b, "stub: regional relay usc", "usc", 120, real=False)
    c = ctx.player("E2E OldS110", kind="stub", env={"T5_STUB_SECONDS": 4}, lobby="v1.1.0")
    login(ctx, c)
    ctx.check("the 1.1.0 player runs the 1.1.0 lobby code", type(c.client).__module__.startswith("t5lobby_v110"),
              type(c.client).__module__)
    if _same_protocol(ctx, c):
        regional_case(ctx, a, c, "stub: 1.1.0 + 1.1.1: the lobby's own relay", "main", 150, real=False)
    else:
        _never_paired(ctx, a, c, "stub: 1.1.0 + this release")
    _relay_dead(ctx, "usc")
    regional_case(ctx, a, b, "stub: usc down: usw", "usw", 160, real=False)


def _relay_tool_run(ctx, real):
    """lobby/tools/relay_e2e.py as it is (its own central lobby, two relay nodes, delay proxies, the 1.1.0 client
    from the git tag), in a process of this run (stopped with it)."""
    tool = os.path.join(harness_root(), "lobby", "tools", "relay_e2e.py")
    if not os.path.isfile(tool):
        raise Skip("no lobby/tools/relay_e2e.py in this tree (regional-relays, 1.1.1)")
    cmd = [sys.executable, tool, "--scenarios", "best,dead,old"]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    if real:
        # (--game-seconds: the tool gives a real match 150 s by default -- too tight next to other agents' games:
        # an idle fight at 180 ms ran past it once, "no result file", while both games still played)
        cmd += ["--exe", ctx.run.exe, "--vfs", os.path.join(ctx.run.game_root, "game", "vfs"), "--game-seconds", "300"]
        if ctx.run.netcode == "lockstep":
            env["T5_RB_MODE"] = "off"
    logf = os.path.join(ctx.dir, "relay_e2e.log")
    with open(logf, "w", encoding="utf-8") as lf:
        pr = subprocess.Popen(cmd, cwd=harness_root(), env=env, stdout=lf, stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL, creationflags=0x08000000 if os.name == "nt" else 0)
        ctx.run.own(pr)
        t_end = time.time() + (1500 if real else 300)
        while pr.poll() is None and time.time() < t_end:
            ctx.sleep(1.0)
        if pr.poll() is None:
            pr.kill()
    text = open(logf, encoding="utf-8", errors="replace").read()
    ctx.check("relay_e2e.py finished in time", pr.returncode is not None and time.time() < t_end, f"exit {pr.returncode}")
    for name in ("best", "dead", "old"):
        m = re.search(rf"== {name}\n(.*?)\n   (PASS|FAIL)([^\n]*)", text, re.S)
        ctx.check(f"relay_e2e {name}", bool(m) and m.group(2) == "PASS",
                  (m.group(2) + m.group(3)) if m else "no result line")
        if m:
            for ln in m.group(1).splitlines():
                if ln.strip().startswith(("match ", "packets", "lobby verdict", "usc stopped", "P1 game", "P2 game")):
                    ctx.note(f"relay_e2e {name}: {ln.strip()[:240]}")
    ctx.check("relay_e2e.py: RELAY E2E OK, exit 0", "RELAY E2E OK" in text and pr.returncode == 0,
              text.strip().splitlines()[-1] if text.strip() else "no output")


def harness_root():
    import e2e_harness
    return e2e_harness.ROOT


@scenario("relay_e2e_tool", "6 netcode", suites=("lobby", "net"),
          desc="lobby/tools/relay_e2e.py with stub games: best (usc), dead (usw), old (1.1.0 client: the lobby's relay)")
def relay_e2e_tool(ctx):
    _relay_tool_run(ctx, real=False)


@scenario("relay_e2e_tool_game", "6 netcode", game=True, suites=("game", "net"),
          desc="lobby/tools/relay_e2e.py --exe: the same three cases with real games (no launcher; idle fighters)")
def relay_e2e_tool_game(ctx):
    _relay_tool_run(ctx, real=True)


# ------------------------------------------------------------------ VSync off in one game (1.1.1)
@scenario("net_vsync_off", "6 netcode", game=True, suites=("game", "net"),
          desc="launcher Settings VSync off (PS3_VSYNC=0) in one game of the match: both still 60 fps, in sync, "
               "a new session and two rematches")
def net_vsync_off(ctx):
    if "vsync" not in core.DEFAULTS:
        raise Skip("no VSync setting in this launcher (vsync-toggle, 1.1.1)")
    game_server(ctx)
    a = ctx.player("E2E VsOff")
    b = ctx.player("E2E VsOn")
    a.app.settings["vsync"] = "off"
    a.app.settings.save()
    login(ctx, a)
    login(ctx, b)
    mid = queue_match(ctx, a, b, "quick")
    rx = re.compile(r"\[display\] res_scale=\S+ vsync=(\d)")
    for k in range(3):
        if k:
            mid = rematch(ctx, a, b)
        if not wait_fight(ctx, mid, (a, b), timeout=150):
            raise Abort("no fight")
        if k == 0:
            got = {}
            for p in (a, b):
                ms = [m.group(1) for ln in log_lines(p) for m in [rx.search(ln)] if m]
                got[p.name] = ms[-1] if ms else None
            ctx.check("the game of the player with VSync off runs vsync=0, the other vsync=1",
                      got == {a.name: "0", b.name: "1"}, got)
        wait_results(ctx, mid, (a, b))
        label = "VSync off/on" + (f", rematch {k}" if k else "")
        row = match_row(ctx, mid, (a, b), "confirmed", label)
        fps_check(ctx, row, (a, b))
        fa = row[a.name]["result_file"].get("fps")
        ctx.check(f"{label}: VSync off does not make the game faster than 60", fa is None or fa <= 61.0, f"fps {fa}")


def log_lines(p):
    out = []
    for g in p.games:
        try:
            with open(g.log_path, encoding="utf-8", errors="replace") as f:
                out += f.read().splitlines()
        except (OSError, TypeError):
            pass
    return out


# ------------------------------------------------------------------ this PC's controller online (1.1.2)
# A player's report on 1.1.1: "my DualSense works only offline". The runtime gives each controller a port in the
# order it finds them (XInput pads first); a DualSense behind another source -- a virtual Xbox pad (DS4Windows,
# DSX), a handheld's own pad, an idle pad -- lands on port 2, which offline is player 2 (it still plays), while
# netplay took the online player from port 1 only. docs/NETPLAY.md "Which controller plays online".
DS_BITS = {"square": 0x8000, "cross": 0x4000, "circle": 0x2000, "triangle": 0x1000}
DS_HAT_BITS = {2: 0x0020, 6: 0x0080, 4: 0x0040}          # hat right / left / down -> RIGHT LEFT DOWN
DS_MASK = sum(DS_BITS.values()) | sum(DS_HAT_BITS.values())
RE_FRAME = re.compile(r"^(\d+) I ([0-9A-Fa-f]{4})[0-9A-Fa-f]{8} ([0-9A-Fa-f]{4})[0-9A-Fa-f]{8} [0-9a-fA-F]{16}"
                      r"(?: ([RP]))?")


class HidMasher:
    """A DualSense on Bluetooth in its extended mode (what Steam / DS4Windows leave it in), as the runtime's
    PS3_PAD_HID_FAKE reads it: every press and release is one input report (0x31, CRC filled in) appended to
    the file. start() mashes face buttons and the d-pad like a person (40-90 ms presses, 60-160 ms apart)."""

    def __init__(self, path, seed=7):
        import random
        import ps_hid_reports as phr     # tools/
        self.phr, self.path, self.rnd = phr, path, random.Random(seed)
        self.n = 0
        self.presses = 0
        self.stop_ev = None
        self.thread = None
        self._write(phr.PadState(), new=True)          # plugged in from the start, nothing held

    def _write(self, state, new=False):
        self.n += 1
        rep = self.phr.padded("dualsense", "bt-ext", self.phr.report("dualsense", "bt-ext", state, counter=self.n))
        with open(self.path, "w" if new else "a") as f:
            f.write(rep.hex() + "\n")

    def _run(self):
        rnd = self.rnd
        while not self.stop_ev.wait(rnd.uniform(0.06, 0.16)):
            face = rnd.choice(sorted(DS_BITS))
            hat = rnd.choice([None, None, 2, 6, 4])
            self._write(self.phr.PadState(buttons={face}, hat=hat))
            self.presses += 1
            if self.stop_ev.wait(rnd.uniform(0.04, 0.09)):
                break
            self._write(self.phr.PadState())
        self._write(self.phr.PadState())

    def start(self):
        import threading
        self.stop_ev = threading.Event()
        self.thread = threading.Thread(target=self._run, name="hid-masher", daemon=True)
        self.thread.start()

    def stop(self):
        if self.thread is not None:
            self.stop_ev.set()
            self.thread.join(2)
            self.thread = None


class ForegroundWatch:
    """Samples the foreground window's process 5x a second: was the player's game ever in front?"""

    def __init__(self, pid):
        import threading
        self.pid, self.samples, self.front = pid, 0, 0
        self.stop_ev = threading.Event()
        self.thread = threading.Thread(target=self._run, name="fg-watch", daemon=True)
        self.thread.start()

    def _run(self):
        import ctypes
        user32 = ctypes.WinDLL("user32")
        user32.GetForegroundWindow.restype = ctypes.c_void_p
        user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        while not self.stop_ev.wait(0.2):
            pid = ctypes.c_ulong(0)
            hwnd = user32.GetForegroundWindow()
            if hwnd:
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            self.samples += 1
            self.front += pid.value == self.pid

    def stop(self):
        self.stop_ev.set()
        self.thread.join(2)


def frames_pressed(path, col, mask, confirmed_only=True):
    """Frames of a netplay frame log (T5_NET_LOG) whose input in column `col` (0 = P1, 1 = P2) holds any of
    `mask`; under rollback only lines whose remote input was confirmed (R) when logged."""
    n = total = 0
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for ln in f:
                m = RE_FRAME.match(ln)
                if not m or (confirmed_only and m.group(4) == "P"):
                    continue
                total += 1
                n += (int(m.group(2 + col), 16) & mask) != 0
    except OSError:
        pass
    return n, total


@scenario("net_dualsense", "6 netcode", game=True, suites=("game", "net"),
          desc="one player plays with a DualSense on Bluetooth (fake HID pad, extended reports) that the runtime "
               "put on port 2 (port 1: the picker's pad file and the keyboard), its game window never in front: "
               "the DualSense's presses reach the other PC, in sync; two matches (two sessions of the running game, "
               "picks made with the pad file in between) (1.1.1 read the online player from port 1 only)")
def net_dualsense(ctx):
    game_server(ctx)
    hid = os.path.join(ctx.dir, "dualsense-bt.txt")
    masher = HidMasher(hid, seed=ctx.run.seed)
    logs = {n: os.path.join(ctx.dir, f"frames-{n}.log") for n in ("pad", "rival")}
    for _f in logs.values():               # (a run folder used before)
        if os.path.exists(_f):
            os.remove(_f)
    a = ctx.player("E2E Pad", devices=True, env={"PS3_PAD_HID_FAKE": f"dualsense,bt,{hid}", "T5_NET_LOG": logs["pad"],
                                                 "PS3_PAD_READ_LOG": os.path.join(ctx.dir, "reads-pad.log")})
    b = ctx.player("E2E Rival", env={"T5_NET_LOG": logs["rival"]})
    login(ctx, a)
    login(ctx, b)
    ds_port = 0
    for k in range(2):
        label = f"DualSense behind port 1, match {k + 1}"
        if k:
            for p in (a, b):
                leave(ctx, p)
            ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 60, "both can search again")
        mid = queue_match(ctx, *((a, b) if k == 0 else (b, a)), "quick")
        if not wait_fight(ctx, mid, (a, b), timeout=300):          # (a busy PC boots slowly)
            raise Abort(f"{label}: no fight")
        col = 0 if a.matches[mid].get("slot") == 0 else 1
        peer0 = frames_pressed(logs["rival"], col, DS_MASK)
        own0 = frames_pressed(logs["pad"], col, DS_MASK, confirmed_only=False)
        g = a.game()
        fg = ForegroundWatch(g.proc.pid if g is not None and g.proc is not None else -1)
        presses0 = masher.presses
        masher.start()
        try:
            wait_results(ctx, mid, (a, b))
        finally:
            masher.stop()
            fg.stop()
        match_row(ctx, mid, (a, b), "confirmed", label)
        if k == 0:
            # port 1 is the picker's pad file's; a controller plugged into this PC (an XInput pad) comes before it
            port_line = log_line(a, r"\[pad\] port \d \(player \d\): HID 'Fake DualSense'") or ""
            m = re.search(r"port (\d) \(player", port_line)
            ds_port = int(m.group(1)) if m else 0
            ctx.check("the runtime put the DualSense (Bluetooth, extended reports) behind port 1: another source "
                      "has port 1", ds_port >= 2 and "Bluetooth" in port_line, port_line)
            kb = log_line(a, r"\[pad\] keyboard -> port 1")
            ctx.check("the keyboard is there too (port 1)", bool(kb), kb)
        ctx.check(f"{label}: the DualSense player's game window was never the foreground window during the fight",
                  fg.samples >= 10 and fg.front == 0, f"{fg.front} of {fg.samples} samples in front")
        ctx.check(f"{label}: netplay took the online player from the DualSense's port {ds_port}",
                  log_has(a, rf"\[netplay\] local player: port {ds_port} now", mid))
        peer = [x - y for x, y in zip(frames_pressed(logs["rival"], col, DS_MASK), peer0)]
        own = [x - y for x, y in zip(frames_pressed(logs["pad"], col, DS_MASK, confirmed_only=False), own0)]
        sent = masher.presses - presses0
        ctx.check(f"{label}: the DualSense's presses reached the other PC", peer[0] >= 30 and sent >= 10,
                  f"{sent} presses sent; on the other PC {peer[0]} of {peer[1]} confirmed frames hold them "
                  f"(player {col + 1}); on this PC {own[0]} of {own[1]} frames")
        ctx.note(f"{label}: DualSense player = P{col + 1} ({'host' if col == 0 else 'joiner'}); {sent} presses; "
                 f"frames with them: other PC {peer[0]}/{peer[1]}, own {own[0]}/{own[1]}; foreground samples "
                 f"{fg.front}/{fg.samples}")


# ------------------------------------------------------------------ own buttons for L2, R2 and the combos (1.1.2)
# Owner: "keybinds must work, also in online gameplay -- R2 and L2 should have their own binds too". One player on
# a remapped keyboard (the launcher's Controls editor writes [keys1]: L2 = Q, R2 = E, 1+2 = O; Q was L1), one on a
# remapped DualSense ([dinput.054C:0CE6]: its L1 button is L2, R1 is R2, the touchpad click is 1+2). The keys come
# from PS3_KEYS_FAKE (patch 0052: the game window is never in front here), the pad from PS3_PAD_HID_FAKE.
BIT = {"L1": 0x0400, "R1": 0x0800, "L2": 0x0100, "R2": 0x0200, "1+2": 0x9000}
REBIND_KEYS = (("L2", "Q"), ("R2", "E"), ("1+2", "O"))
REBIND_PAD = (("L2", "B5"), ("R2", "B6"), ("1+2", "B14"))           # the pad's L1, R1, touchpad click
PAD_PRESS = {"L2": {"l1"}, "R2": {"r1"}, "1+2": {"touchpad"}}


def write_rebinds(p, keys=False, pad=False):
    """The player's controls.ini, written by the launcher's own editor (launcher/controls_edit.py) where the game
    reads it; XInput off (a pad plugged into this PC must not play along)."""
    import controls_edit as ce
    from t5lobby.padmap import DINPUT, KEYS1
    path = ce.controls_path(p.out, {})
    ed = ce.ControlsEditor.load(path)
    if keys:
        kb = ce.DeviceRef(KEYS1, 0, 0, 0)
        for key, src in REBIND_KEYS:
            ed.bind(kb, ce.SCOPE_KIND, key, [src])
    if pad:
        ds = ce.DeviceRef(DINPUT, 1, 0x054C, 0x0CE6)
        for key, src in REBIND_PAD:
            ed.bind(ds, ce.SCOPE_MODEL, key, [src])
    ed.doc.set_value("general", "xinput", "0")
    ed.save()
    return path


class KeyMasher:
    """Presses the bound keys in turn by rewriting the PS3_KEYS_FAKE file (60-120 ms each, 80-160 ms apart)."""

    def __init__(self, path, seed=3):
        import random
        self.path, self.rnd = path, random.Random(seed)
        self.presses = {k: 0 for k, _ in REBIND_KEYS}
        self.stop_ev = self.thread = None
        self._write("")

    def _write(self, text):
        with open(self.path, "w") as f:
            f.write(text)

    def _run(self):
        rnd = self.rnd
        while not self.stop_ev.wait(rnd.uniform(0.08, 0.16)):
            key, src = rnd.choice(REBIND_KEYS)
            self._write(src + (" RIGHT" if rnd.random() < 0.3 else ""))
            self.presses[key] += 1
            if self.stop_ev.wait(rnd.uniform(0.06, 0.12)):
                break
            self._write("")
        self._write("")

    def start(self):
        import threading
        self.stop_ev = threading.Event()
        self.thread = threading.Thread(target=self._run, name="key-masher", daemon=True)
        self.thread.start()

    def stop(self):
        if self.thread is not None:
            self.stop_ev.set()
            self.thread.join(2)
            self.thread = None


class PadRebindMasher(HidMasher):
    """The DualSense presses its L1, R1 and touchpad click in turn (the remapped buttons)."""

    def __init__(self, path, seed=5):
        super().__init__(path, seed)
        self.counts = {k: 0 for k in PAD_PRESS}

    def _run(self):
        rnd = self.rnd
        while not self.stop_ev.wait(rnd.uniform(0.08, 0.16)):
            key = rnd.choice(sorted(PAD_PRESS))
            self._write(self.phr.PadState(buttons=PAD_PRESS[key], hat=2 if rnd.random() < 0.3 else None))
            self.counts[key] += 1
            self.presses += 1
            if self.stop_ev.wait(rnd.uniform(0.06, 0.12)):
                break
            self._write(self.phr.PadState())
        self._write(self.phr.PadState())


def frames_with_mask(path, col, mask, confirmed_only=True):
    """Frames whose input in `col` holds all of `mask`."""
    n = 0
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for ln in f:
                m = RE_FRAME.match(ln)
                if m and not (confirmed_only and m.group(4) == "P") and (int(m.group(2 + col), 16) & mask) == mask:
                    n += 1
    except OSError:
        pass
    return n


def _rebind_counts(path, col, confirmed_only=True):
    return {k: frames_with_mask(path, col, b, confirmed_only) for k, b in BIT.items()}


@scenario("net_rebind", "6 netcode", game=True, suites=("game", "net"),
          desc="own buttons for L2, R2 and the 1+2 combo, set in the launcher's Controls editor: one player on a "
               "remapped keyboard, the other on a remapped DualSense; the bound buttons reach the other PC as L2, R2 "
               "and 1+2 (and never as what those keys and buttons were before), in sync")
def net_rebind(ctx):
    game_server(ctx)
    keys_file = os.path.join(ctx.dir, "keys.txt")
    hid = os.path.join(ctx.dir, "dualsense-bt.txt")
    km = KeyMasher(keys_file, seed=ctx.run.seed)
    pm = PadRebindMasher(hid, seed=ctx.run.seed + 1)
    logs = {n: os.path.join(ctx.dir, f"frames-{n}.log") for n in ("keys", "pad")}
    for _f in logs.values():               # (a run folder used before)
        if os.path.exists(_f):
            os.remove(_f)
    a = ctx.player("E2E Keys", devices=True, env={"PS3_KEYS_FAKE": keys_file, "PS3_PAD_DEVICES": "0",
                                                  "T5_NET_LOG": logs["keys"]})
    b = ctx.player("E2E PadMap", devices=True, env={"PS3_PAD_HID_FAKE": f"dualsense,bt,{hid}",
                                                    "T5_NET_LOG": logs["pad"]})
    ini_a, ini_b = write_rebinds(a, keys=True), write_rebinds(b, pad=True)
    ctx.note(f"{a.name}: {ini_a}: " + " | ".join(l for l in open(ini_a).read().splitlines() if "=" in l))
    ctx.note(f"{b.name}: {ini_b}: " + " | ".join(l for l in open(ini_b).read().splitlines() if "=" in l))
    login(ctx, a)
    login(ctx, b)
    mid = queue_match(ctx, a, b, "quick")
    if not wait_fight(ctx, mid, (a, b), timeout=300):          # (a busy PC boots slowly)
        raise Abort("no fight")
    km.start()
    pm.start()
    try:
        wait_results(ctx, mid, (a, b))
    finally:
        km.stop()
        pm.stop()
    match_row(ctx, mid, (a, b), "confirmed", "remapped keyboard vs remapped pad")
    ctx.check("the keyboard player's game reads the keys from PS3_KEYS_FAKE",
              bool(log_line(a, r"PS3_KEYS_FAKE")), log_line(a, r"\[pad\] keyboard"))
    ca = 0 if a.matches[mid].get("slot") == 0 else 1
    for who, peer, col, sent, label in ((a, b, ca, km.presses, "keyboard (Q E O)"),
                                        (b, a, 1 - ca, pm.counts, "DualSense (L1 R1 touchpad)")):
        theirs = _rebind_counts(logs["pad" if who is a else "keys"], col)
        own = _rebind_counts(logs["keys" if who is a else "pad"], col, confirmed_only=False)
        ctx.check(f"{who.name}'s {label}: L2, R2 and 1+2 arrive on the other PC",
                  all(theirs[k] >= 5 for k in ("L2", "R2", "1+2")) and all(sent[k] >= 3 for k in sent),
                  f"sent {sent}; frames on the other PC {theirs}; on this PC {own}")
        ctx.check(f"{who.name}'s {label}: never what those buttons were before (L1 / R1)",
                  theirs["L1"] == 0 and theirs["R1"] == 0, f"frames with L1 {theirs['L1']}, R1 {theirs['R1']}")
        ctx.note(f"{who.name} (P{col + 1}): sent {sent}; other PC frames {theirs}; own frames {own}")


@scenario("offline_rebind", "8 launcher", game=True, suites=("game",),
          desc="offline: the same remapped keyboard (Q E O = L2 R2 1+2) and DualSense (L1 R1 touchpad = L2 R2 1+2), "
               "set in the launcher's Controls editor: the game's own pad reads get L2, R2 and 1+2")
def offline_rebind(ctx):
    keys_file = os.path.join(ctx.dir, "keys.txt")
    hid = os.path.join(ctx.dir, "dualsense-bt.txt")
    reads = os.path.join(ctx.dir, "reads.log")
    for _f in (keys_file, hid, reads):           # (a run folder used before)
        if os.path.exists(_f):
            os.remove(_f)
    km = KeyMasher(keys_file, seed=ctx.run.seed)
    pm = PadRebindMasher(hid, seed=ctx.run.seed + 1)
    a = ctx.player("E2E Offline", devices=True, env={"PS3_KEYS_FAKE": keys_file, "PS3_PAD_HID_FAKE":
                                                     f"dualsense,bt,{hid}", "PS3_PAD_READ_LOG": reads,
                                                     "PS3_PAD_FILE": ""})
    write_rebinds(a, keys=True, pad=True)
    g = a.app.start_game({})                        # Play offline: the launcher's own start, no netplay
    if g is None:
        raise Abort("the game did not start")

    def title_reads():
        try:
            with open(reads, encoding="utf-8", errors="replace") as f:
                return sum(1 for ln in f if ln.rstrip().endswith(" G"))
        except OSError:
            return 0
    if not ctx.wait(lambda: title_reads() > 100, 120, "the game reads its pads (title)"):
        raise Abort("no pad reads")
    port_line = log_line(a, r"\[pad\] port \d \(player \d\): HID 'Fake DualSense'") or ""
    ctx.check("offline, the DualSense is player 1 (nothing else on port 1)", "port 1 (player 1)" in port_line,
              port_line)
    t0 = time.perf_counter_ns()
    km.start()
    ctx.sleep(6)
    km.stop()
    t1 = time.perf_counter_ns()
    pm.start()
    ctx.sleep(6)
    pm.stop()
    t2 = time.perf_counter_ns()
    ctx.sleep(1)
    got = {"keys": {k: 0 for k in BIT}, "pad": {k: 0 for k in BIT}}
    with open(reads, encoding="utf-8", errors="replace") as f:
        for ln in f:
            parts = ln.split()
            if len(parts) != 5 or parts[4] != "G" or parts[1] != "1":
                continue
            t, b = int(parts[0]), int(parts[2], 16)
            who = "keys" if t0 <= t < t1 else "pad" if t1 <= t < t2 else None
            if who:
                for k, m in BIT.items():
                    got[who][k] += (b & m) == m
    for who, sent in (("keys", km.presses), ("pad", pm.counts)):
        ctx.check(f"offline {who}: the game reads L2, R2 and 1+2", all(got[who][k] >= 3 for k in ("L2", "R2", "1+2")),
                  f"sent {sent}; reads holding them {got[who]}")
        ctx.check(f"offline {who}: never L1 / R1 (what the keys and buttons were before)",
                  got[who]["L1"] == 0 and got[who]["R1"] == 0, got[who])
    ctx.note(f"offline reads: keyboard {got['keys']} (sent {km.presses}), pad {got['pad']} (sent {pm.counts})")
    g.stop()


# ============================================================================== 7. failures
def _two(ctx, n1, n2, **kw):
    game_server(ctx, **kw)
    a = ctx.player(n1)
    b = ctx.player(n2)
    login(ctx, a)
    login(ctx, b)
    return a, b


def _next_match_ok(ctx, a, b, label):
    for p in (a, b):
        leave(ctx, p)
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 60, f"{label}: both can search again")
    mid = queue_match(ctx, a, b, "quick")
    wait_fight(ctx, mid, (a, b), timeout=180)
    wait_results(ctx, mid, (a, b))
    match_row(ctx, mid, (a, b), "confirmed", label)
    return mid


@scenario("fail_close_window", "7 failures", game=True, suites=("game",),
          desc="Alt+F4 / closing the window mid-match = quit = forfeit; the next match starts a fresh game")
def fail_close_window(ctx):
    a, b = _two(ctx, "E2E Fay", "E2E Gus")
    mid = queue_match(ctx, a, b, "quick")
    wait_fight(ctx, mid, (a, b))
    ctx.sleep(12)
    n = close_window(b)
    ctx.note(f"WM_CLOSE to {b.name}'s game ({n} window(s))")
    ctx.wait(lambda: not b.game_running(), 20, "the closed game ends itself")
    ctx.check("exit code 7", game_exit_code(b) == 7, game_exit_code(b))
    wait_results(ctx, mid, (a, b), 90)
    mb = b.matches.get(mid, {})
    ctx.check("lobby: forfeit (quit), the closer blamed and lost", mb.get("status") == "forfeit" and mb.get("reason") == "quit"
              and mb.get("blame") == "you" and mb.get("winner") == 1 - (mb.get("slot") or 0),
              f"{mb.get('status')} {mb.get('reason')} blame {mb.get('blame')} winner {mb.get('winner')} slot {mb.get('slot')}")
    ctx.check("quit reported without asking the player", not any(n_.get("kind") == "ask_result" for _t, n_ in b.notes))
    rf_b, rf_a = b.result_file(mid) or {}, a.result_file(mid) or {}
    ctx.check("result files: quit / peer_quit", rf_b.get("reason") == "quit" and rf_a.get("reason") == "peer_quit",
              f"{rf_b.get('reason')} / {rf_a.get('reason')}")
    games_before = len(b.games)
    _next_match_ok(ctx, a, b, "next match after the quit")
    ctx.check("the closer's launcher started a fresh game; the other kept its game",
              len(b.games) == games_before + 1 and len(a.games) == 1, f"{len(b.games)} / {len(a.games)}")


@scenario("fail_kill", "7 failures", game=True, suites=("game",),
          desc="a game killed mid-match counts as a crash (void, blamed); the next match works")
def fail_kill(ctx):
    a, b = _two(ctx, "E2E Hal", "E2E Ivy")
    mid = queue_match(ctx, a, b, "quick")
    wait_fight(ctx, mid, (a, b))
    ctx.sleep(12)
    ctx.check("game killed", kill_game(b))
    wait_results(ctx, mid, (a, b), 90)
    hist = [h for m_, h in b.tab.driver.history if m_ == mid]
    ctx.check("the killed side reports a crash", hist and hist[-1].get("source") == "crash", hist)
    mb = b.matches.get(mid, {})
    ctx.check("lobby: void (crash), the crashed side blamed", mb.get("status") == "void" and mb.get("reason") == "crash"
              and mb.get("blame") == "you", f"{mb.get('status')} {mb.get('reason')} blame {mb.get('blame')}")
    ha = [h for m_, h in a.tab.driver.history if m_ == mid]
    ctx.note(f"the survivor reported {ha[-1] if ha else None}")
    ctx.check("the player is told", b.saw_status("stopped unexpectedly"), b.status_text())
    _next_match_ok(ctx, a, b, "next match after the crash")


@scenario("fail_net_cut", "7 failures", game=True, suites=("game",),
          desc="the network between the games is cut mid-match: both report a disconnect, void, no blame")
def fail_net_cut(ctx):
    a, b = _two(ctx, "E2E Jo", "E2E Kim")
    ctx.shaper.set(10, 0, 0)
    mid = queue_match(ctx, a, b, "quick")
    wait_fight(ctx, mid, (a, b))
    ctx.sleep(10)
    t = time.time()
    ctx.shaper.cut = True
    ctx.note("link cut (all packets dropped both ways)")
    wait_results(ctx, mid, (a, b), 120)
    ctx.note(f"results after {time.time() - t:.0f} s")
    ha = [h for m_, h in a.tab.driver.history if m_ == mid]
    hb = [h for m_, h in b.tab.driver.history if m_ == mid]
    ctx.check("both report a disconnect", ha and hb and ha[-1].get("source") == "disconnect" and
              hb[-1].get("source") == "disconnect", f"{ha[-1] if ha else None} / {hb[-1] if hb else None}")
    ma = a.matches.get(mid, {})
    ctx.check("lobby: void (connection), nobody blamed", ma.get("status") == "void" and ma.get("reason") == "connection"
              and ma.get("blame") is None, f"{ma.get('status')} {ma.get('reason')} blame {ma.get('blame')}")
    ctx.shaper.cut = False
    _next_match_ok(ctx, a, b, "next match after the cut")


@scenario("fail_restart_between", "7 failures", game=True, suites=("game",),
          desc="one player closes the game between matches; Rematch then starts it fresh (fresh vs played game), "
               "then a rematch in that session")
def fail_restart_between(ctx):
    a, b = _two(ctx, "E2E Lea", "E2E Moe")
    mid = queue_match(ctx, a, b, "quick")
    wait_fight(ctx, mid, (a, b))
    wait_results(ctx, mid, (a, b))
    match_row(ctx, mid, (a, b), "confirmed", "match 1")
    status1 = b.matches[mid].get("status")
    n = close_window(b)
    ctx.note(f"{b.name} closes the game at the result screen ({n} window(s))")
    ctx.wait(lambda: not b.game_running(), 20, "the game closed")
    ctx.note(f"exit code {game_exit_code(b)}")
    ctx.sleep(1)
    hist = [h for m_, h in b.tab.driver.history if m_ == mid]
    ctx.check("nothing more reported for the finished match", len(hist) == 1, hist)
    mid2 = rematch(ctx, a, b)
    ctx.check("rematch with a new connection (the game is gone)", not a.matches[mid2].get("cont"))
    wait_fight(ctx, mid2, (a, b), timeout=180)
    wait_results(ctx, mid2, (a, b))
    match_row(ctx, mid2, (a, b), "confirmed", "match 2: fresh game vs played game")
    ctx.check("the closer runs a new game, the other the same one", len(b.games) == 2 and len(a.games) == 1)
    mid3 = rematch(ctx, a, b)
    wait_fight(ctx, mid3, (a, b))
    wait_results(ctx, mid3, (a, b))
    match_row(ctx, mid3, (a, b), "confirmed", "match 3: rematch in that session")
    ctx.check("match 1 stays confirmed", status1 == "confirmed")


@scenario("version_lobby", "7 failures", suites=("quick", "lobby"),
          desc="another build in the lobby: marked, never paired by the queue, room join and challenge refused; "
               "a server pinned to one build and an old lobby protocol are refused at the door")
def version_lobby(ctx):
    stub_server(ctx)
    a = ctx.player("E2E Ned", kind="stub")
    login(ctx, a)
    c = ctx.player("E2E Old", kind="stub")
    ob = other_build(c)
    c.tab._build_info = lambda: (ob, None)
    login(ctx, c)
    ctx.wait(lambda: any("other version" in str(c.tab.tv_players.item(i, "values")) for i in c.tab.tv_players.get_children()),
             10, "the lobby list marks the other build")
    create_room(a)
    ctx.wait(lambda: len(c.tab.tv_rooms.get_children()) == 1, 10, "room listed")
    ctx.check("the room list marks the other build", "other version" in str(c.tab.tv_rooms.item(
        c.tab.tv_rooms.get_children()[0], "values")))
    t = time.time()
    c.tab.tv_rooms.selection_set(c.tab.tv_rooms.get_children()[0])
    c.press("join")
    ctx.wait(lambda: c.saw_status("different build", t), 10, "joining a room of another build is refused")
    a.press("leave")
    ctx.wait(lambda: a.action_on("quick"), 10)
    t = time.time()
    a.press("quick")
    c.press("quick")
    ctx.check("queue never pairs different builds", not ctx.wait(lambda: latest(c, "match_found", t), 8, fail=False))
    a.press("cancel")
    c.press("cancel")
    ctx.sleep(1)
    c.tab.tv_players.selection_set(a.client.me["id"])
    t = time.time()
    c.press("challenge")
    ctx.wait(lambda: c.saw_status("different build", t), 10, "challenging another build is refused")
    # a server that accepts one build only (T5L_BUILDS), and a launcher with an older lobby protocol
    from t5lobby import proto
    from t5lobby.client import LobbyClient
    from t5lobby.proto import LobbyError
    mine, _ = a.tab._build_info()
    for p in (a, c):
        p.logout()
    ctx.wait(lambda: a.tab.client is None and c.tab.client is None, 10, "both log out")
    ctx.server.env["T5L_BUILDS"] = mine.build_id
    ctx.server.restart()
    t = time.time()
    c.tab.do_login("guest")
    ctx.wait(lambda: c.saw_status("not accepted by this server", t), 15,
             "a server pinned to one build refuses another at the door, with a sentence to update")
    ctx.check("... and the other build is not logged in", not c.logged_in())
    old = proto.PROTO_VERSION
    cl = LobbyClient(ctx.server.addr, mine)
    try:
        proto.PROTO_VERSION = old - 1 if old > 1 else old + 1
        try:
            cl.connect()
            ctx.check("an older lobby protocol is refused", False, "connected")
        except LobbyError as e:
            ctx.check("an older lobby protocol is refused", e.code == proto.E_PROTO and "update" in e.msg, f"{e.code}: {e.msg}")
    finally:
        proto.PROTO_VERSION = old
        cl.close()


@scenario("fail_version", "7 failures", game=True, suites=("game",),
          desc="two games told different build ids refuse each other: no fight, a disconnect for both, void; "
               "the next match with equal builds plays")
def fail_version(ctx):
    a, b = _two(ctx, "E2E Ned", "E2E Ora")
    # the games themselves: one told another build id
    ctx.shaper.build_override[b.name] = "e2e-tampered-build"
    mid = queue_match(ctx, a, b, "quick")
    wait_results(ctx, mid, (a, b), 150)
    ma = a.matches.get(mid, {})
    segs = [parse_segment(p.log_segment(mid)) for p in (a, b)]
    ctx.check("the games refused each other (build mismatch), no fight", all(s["build_mismatch"] for s in segs[:1]) and
              not any(fight_started(p, mid) for p in (a, b)),
              f"logs {[s['build_mismatch'] for s in segs]}, lost {[s['lost'] for s in segs]}")
    ctx.check("lobby: void, nobody rated", ma.get("status") == "void", f"{ma.get('status')} {ma.get('reason')}")
    hist = [h for p in (a, b) for m_, h in p.tab.driver.history if m_ == mid]
    ctx.note(f"reports: {hist}")
    ctx.shaper.build_override.clear()
    _next_match_ok(ctx, a, b, "next match with equal builds")


# ============================================================================== 8. launcher extras
@scenario("report_problem", "8 launcher", suites=("quick", "lobby"),
          desc="Report a problem after a match: one zip in our own folder, no user/PC/lobby names, IPs, tokens or keys")
def report_problem(ctx):
    import problem_report as report
    import problem_report_ui as report_ui
    import core
    stub_server(ctx)
    a = ctx.player("E2E Pia", kind="stub", password="pia-pass-1")
    b = ctx.player("E2E Rex", kind="stub")
    login(ctx, a, "register")
    login(ctx, b)
    mid = queue_match(ctx, a, b, "quick")
    wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
    # a real game log from this run when there is one (names, HUD lines, netplay lines), plus the lines an
    # internet match leaves (a public address, a match key)
    logs = os.path.join(a.out, "logs")
    real = [p for p in ctx.run.real_logs if os.path.isfile(p)]
    pub = "81.2.69.142"
    synth = os.path.join(logs, "game-29991231-235959.log")
    with open(synth, "w", encoding="utf-8") as f:
        if real:
            with open(real[-1], encoding="utf-8", errors="replace") as src:
                f.write(src.read()[-400000:])
        f.write(f"[netplay] calling {pub}:61234 while waiting (lobby punch / relay path)\n"
                f"[netplay] lobby match {mid} (path direct, measured rtt 31 ms)\n"
                f"[df] frame 1061: HUD identity: P1 'E2E Pia' rank 0, P2 'E2E Rex' rank 0\n"
                f"T5_NET_KEY=0123456789abcdef0123456789abcdef\n")
    root = os.path.join(ctx.dir, "install")
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, "launcher.json"), "w") as f:
        json.dump(dict(a.app.settings), f)
    llog = os.path.join(root, "launcher.log")
    with open(llog, "w") as f:
        f.write(f"2026-10-18 23:00:00 status: Connecting to {pub}:7781...\n")
    desk = os.path.join(ctx.dir, "Desktop")
    os.makedirs(desk, exist_ok=True)
    s = a.app.settings
    labels = {"display": dict(core.DISPLAY_MODES), "input_delay": core.INPUT_DELAYS}      # as t5dr_launcher.pyw
    if hasattr(core, "INTERNAL_RES_LABELS"):
        labels["internal_res"] = core.INTERNAL_RES_LABELS
    elif hasattr(core, "RENDER_SCALES"):
        labels["render_scale"] = core.RENDER_SCALES
    lines = report.settings_lines(s, labels, s.env_overrides(), s.out_dir)
    online_info = a.tab.report_info()

    def make_context():
        return report.Context(s.out_dir, root=root, launcher_log=llog, settings_lines=lines,
                              release={"version": "e2e"}, build_info=lambda: report.build_info_for(s.out_dir, {}, root),
                              online_dir=a.tab.user_dir, online_info=online_info)
    dlg = report_ui.ReportDialog(ctx.run.root, make_context, desk, reveal=None, visible=False)
    dlg.save()
    ctx.wait(lambda: dlg.result is not None or dlg.error is not None, 60, "the report zip is made")
    dlg.close()
    res = dlg.result
    if res is None:
        raise Abort(f"report failed: {dlg.error}")
    ctx.check("one zip, in the folder it was told (not the real Desktop)", os.path.dirname(res.path) == desk and
              res.path.endswith(".zip"), res.path)
    names = [m["name"] for m in res.members]
    ctx.note(f"zip {os.path.basename(res.path)} {res.zip_size} bytes: {names}; removed {dict(res.counts)}")
    ctx.check("zip has the system info, game log and the online files", "system.txt" in names and
              any(n.startswith("logs/") for n in names) and any(n.startswith("online/") for n in names), names)
    token = (a.tab._saved_session() or {}).get("token") or ""
    keys = set(re.findall(r'"T5_NET_KEY": "([^"]+)"', open(os.path.join(a.out, "logs", "online", "ctl", "cmd.json")).read())
               if os.path.exists(os.path.join(a.out, "logs", "online", "ctl", "cmd.json")) else [])
    user = getpass.getuser()
    pc = os.environ.get("COMPUTERNAME", "")
    leaks = {}
    with zipfile.ZipFile(res.path) as z:
        for n in z.namelist():
            data = z.read(n)
            text = data.decode("utf-8", "replace")
            for label, needle in (("windows user", user), ("pc name", pc), ("public ip", pub), ("login token", token),
                                  ("match key", "0123456789abcdef0123456789abcdef"),
                                  *(("match key", k) for k in keys),
                                  ("own lobby name", "E2E Pia"), ("opponent's lobby name", "E2E Rex")):
                if needle and len(needle) >= 3 and re.search(r"(?<![A-Za-z0-9])" + re.escape(needle) + r"(?![A-Za-z0-9])",
                                                             text, re.I):
                    leaks.setdefault(label, []).append(n)
    for label in ("windows user", "pc name", "public ip", "login token", "match key"):
        ctx.check(f"zip: no {label}", label not in leaks, leaks.get(label))
    ctx.check("zip: no lobby player names (own or opponent)", "own lobby name" not in leaks and
              "opponent's lobby name" not in leaks, {k: v for k, v in leaks.items() if "name" in k})


class _Resp:
    def __init__(self, body=b"", headers=None):
        self.body = io.BytesIO(body)
        self.headers = headers or {}

    def read(self, n=-1):
        return self.body.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def close(self):
        pass


@scenario("update_check", "8 launcher", suites=("quick", "lobby"),
          desc="the update check and download against mocked GitHub answers (no network): offer, cache, 304, "
               "rate limit, draft, 404, foreign host, signature (unsigned / other key refused), checksum, stage and "
               "swap keeping native/")
def update_check(ctx):
    import updater as up
    import release_sig
    # The shipped launcher trusts the owner's release key only; this fake release is signed with a stand-in key
    # of this scenario, trusted for the scenario's run only (the shipped key list is put back afterwards).
    seed = hashlib.sha256(b"t5dr e2e update_check stand-in release key").digest()
    shipped = up.RELEASE_PUBLIC_KEYS
    lobby_fetcher = up.fetch_lobby_release
    up.RELEASE_PUBLIC_KEYS = (release_sig.public_key(seed).hex(),)
    up.fetch_lobby_release = lambda: None       # exercise GitHub fallback without a real lobby connection
    try:
        _update_check(ctx, up, release_sig, seed)
    finally:
        up.RELEASE_PUBLIC_KEYS = shipped
        up.fetch_lobby_release = lobby_fetcher


def _update_check(ctx, up, release_sig, seed):
    inst = os.path.join(ctx.dir, "T5DR-Online-1.0.0")
    os.makedirs(os.path.join(inst, "launcher"), exist_ok=True)
    os.makedirs(os.path.join(inst, "native", "gamedata"), exist_ok=True)
    with open(os.path.join(inst, "release.json"), "w") as f:
        json.dump({"version": "1.0.0"}, f)
    with open(os.path.join(inst, "launcher", "t5dr_launcher.pyw"), "w") as f:
        f.write("# old launcher\n")
    with open(os.path.join(inst, "native", "gamedata", "save.bin"), "wb") as f:
        f.write(b"player save")
    with open(os.path.join(inst, "launcher.json"), "w") as f:
        json.dump({"nickname": "keep me"}, f)
    # the new release zip
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("T5DR-Online-1.0.1/release.json", json.dumps({"version": "1.0.1"}))
        z.writestr("T5DR-Online-1.0.1/launcher/t5dr_launcher.pyw", "# new launcher\n")
    zbytes = buf.getvalue()
    sha = hashlib.sha256(zbytes).hexdigest()
    base = "https://github.com/TheWishin/T5DROnline/releases/download/v1.0.1/"

    def release_json(**over):
        d = {"tag_name": "v1.0.1", "name": "T5DR Online 1.0.1", "draft": False, "prerelease": False,
             "html_url": "https://github.com/TheWishin/T5DROnline/releases/tag/v1.0.1", "published_at": "2026-10-19T00:00:00Z",
             "body": "## Fixes\n- rematch\n\n---\n| Code ID | `0123456789abcdef` |",
             "assets": [{"name": "T5DR-Online-1.0.1.zip", "browser_download_url": base + "T5DR-Online-1.0.1.zip",
                         "size": len(zbytes), "state": "uploaded", "digest": f"sha256:{sha}"},
                        {"name": "SHA256SUMS", "browser_download_url": base + "SHA256SUMS", "size": 100, "state": "uploaded"},
                        {"name": "SHA256SUMS.sig", "browser_download_url": base + "SHA256SUMS.sig", "size": 300,
                         "state": "uploaded"}]}
        d.update(over)
        return json.dumps(d).encode()

    calls = []
    sums = f"{sha}  T5DR-Online-1.0.1.zip\n".encode()
    plan = {"api": ("ok", release_json()), "zip": zbytes, "sums": sums,
            "sig": release_sig.make_sig_file(seed, "1.0.1", sums).encode()}

    def opener(url, headers=None, kind="download", timeout=None):
        calls.append((url, dict(headers or {})))
        if not up.url_allowed(url, kind):
            raise up.UpdateError("refused " + url)
        if kind == "api":
            what, body = plan["api"]
            if what == "ok":
                return _Resp(body, {"ETag": '"e2e-etag"'})
            raise urllib.error.HTTPError(url, what, "mock", body or {}, None)
        if url.endswith("SHA256SUMS"):
            return _Resp(plan["sums"])
        if url.endswith("SHA256SUMS.sig"):
            return _Resp(plan["sig"])
        return _Resp(plan["zip"], {"Content-Length": str(len(plan["zip"]))})
    cache = os.path.join(inst, up.CACHE_FILE)
    now = time.time()
    rel, prob = up.check_latest(cache, opener=opener, now=now)
    ctx.check("published newer release offered", rel and rel["version"] == "1.0.1" and up.is_newer(rel["version"],
              up.local_version(inst)) and prob is None, f"{rel and rel['version']} {prob}")
    ctx.check("release notes summary and code id read", rel and "rematch" in rel["notes"] and rel["code_id"] == "0123456789abcdef")
    # 1.1.7: every start asks again (conditionally); only an explicit max_age reuses a younger answer.
    plan["api"] = (304, None)
    n = len(calls)
    rel2, _ = up.check_latest(cache, opener=opener, now=now + 60)
    ctx.check("next start within the hour: asks again, conditionally (ETag), 304 keeps the release",
              len(calls) == n + 1 and calls[-1][1].get("If-None-Match") == '"e2e-etag"' and rel2
              and rel2["version"] == "1.0.1")
    n = len(calls)
    rel2b, _ = up.check_latest(cache, opener=opener, now=now + 90, max_age=3600)
    ctx.check("max_age: a younger answer reused, no request", len(calls) == n and rel2b and rel2b["version"] == "1.0.1")
    rel3, prob3 = up.check_latest(cache, force=True, opener=opener, now=now + 120)
    ctx.check("forced check: conditional request (ETag), 304 keeps the release",
              calls[-1][1].get("If-None-Match") == '"e2e-etag"' and rel3 and rel3["version"] == "1.0.1", prob3)
    plan["api"] = (403, {"X-RateLimit-Reset": str(int(now + 1800))})
    rel4, prob4 = up.check_latest(cache, force=True, opener=opener, now=now + 180)
    ctx.check("rate limit: a sentence, no offer", rel4 is None and prob4 and "limit" in prob4.lower(), prob4)
    n = len(calls)
    _rel5, prob5 = up.check_latest(cache, force=True, opener=opener, now=now + 240)
    ctx.check("rate limit remembered until GitHub's reset (no request)", len(calls) == n and prob5 and "wait" in prob5, prob5)
    os.remove(cache)
    plan["api"] = ("ok", release_json(draft=True))
    rel6, prob6 = up.check_latest(cache, force=True, opener=opener, now=now)
    ctx.check("a draft is never offered", rel6 is None and prob6, prob6)
    plan["api"] = (404, None)
    rel7, prob7 = up.check_latest(cache, force=True, opener=opener, now=now)
    ctx.check("no published release (404): nothing offered, no error", rel7 is None and prob7 is None, prob7)
    bad = json.loads(release_json())
    bad["assets"][0]["browser_download_url"] = "https://evil.example.com/T5DR-Online-1.0.1.zip"
    plan["api"] = ("ok", json.dumps(bad).encode())
    rel8, prob8 = up.check_latest(cache, force=True, opener=opener, now=now)
    ctx.check("an asset on another host is refused", rel8 is None and prob8 and "not on this project" in prob8, prob8)
    # download, verify, stage
    unsigned = json.loads(release_json())
    unsigned["assets"] = [a for a in unsigned["assets"] if a["name"] != "SHA256SUMS.sig"]
    try:
        up.prepare_update(up.parse_release(unsigned), root=inst, opener=opener, need_python=False)
        ctx.check("an unsigned release is refused", False, "it was staged")
    except up.UpdateError as e:
        ctx.check("an unsigned release is refused, nothing changed", "not signed" in str(e) and
                  up.local_version(inst) == "1.0.0" and not any(os.path.exists(d) for d in up.stage_roots(inst)), str(e))
    rel = up.parse_release(json.loads(release_json()))
    plan["sig"] = release_sig.make_sig_file(hashlib.sha256(b"somebody else's key").digest(), "1.0.1", sums).encode()
    try:
        up.prepare_update(rel, root=inst, opener=opener, need_python=False)
        ctx.check("a release signed by another key is refused", False, "it was staged")
    except up.UpdateError as e:
        ctx.check("a release signed by another key is refused, nothing changed", "signature check" in str(e) and
                  up.local_version(inst) == "1.0.0" and not any(os.path.exists(d) for d in up.stage_roots(inst)), str(e))
    plan["sig"] = release_sig.make_sig_file(seed, "1.0.1", sums).encode()
    plan["zip"] = zbytes[:-1] + bytes([zbytes[-1] ^ 1])
    try:
        up.prepare_update(rel, root=inst, opener=opener, need_python=False)
        ctx.check("a damaged download is refused", False, "it was staged")
    except up.UpdateError as e:
        ctx.check("a damaged download is refused, nothing changed", "SHA-256" in str(e) or "damaged" in str(e) or
                  "not a readable zip" in str(e), str(e))
    ctx.check("old version still installed", up.local_version(inst) == "1.0.0")
    plan["zip"] = zbytes
    staged = up.prepare_update(rel, root=inst, opener=opener, need_python=False)
    ctx.check("the verified release is staged next to the install", os.path.isfile(os.path.join(staged["new"], "release.json")),
              staged)
    try:
        up.swap(inst, staged["new"], os.path.join(staged["sroot"], "backup"), "1.0.1", expect_python=False)
        ctx.check("swap: the new version is installed", up.local_version(inst) == "1.0.1")
        ctx.check("swap: native\\ and launcher.json kept", open(os.path.join(inst, "native", "gamedata", "save.bin"), "rb").read()
                  == b"player save" and json.load(open(os.path.join(inst, "launcher.json")))["nickname"] == "keep me")
    except Exception as e:      # noqa: BLE001
        ctx.check("swap", False, repr(e))


@scenario("i18n_de", "8 launcher", suites=("quick", "lobby"),
          desc="the Online tab in German: register, guest, quick match, accept, result, rematch offer and Leave, the "
               "problem report -- no launcher error, every text the tab shows has a German entry")
def i18n_de(ctx):
    try:
        from t5lobby import i18n
    except ImportError:
        raise Skip("this launcher has no translations (i18n is not merged)")
    prev = i18n.language()
    i18n.set_language("de")
    i18n.clear_missing()
    try:
        stub_server(ctx)
        a = ctx.player("E2E Uwe", kind="stub", password="uwe-pass-1")
        b = ctx.player("E2E Vera", kind="stub")
        ctx.check("the tab is built in German", a.tab.b_guest.cget("text") == i18n.t("Play as guest") != "Play as guest",
                  a.tab.b_guest.cget("text"))
        login(ctx, a, "register")
        login(ctx, b, "guest")
        t = time.time()
        a.press("quick")
        ctx.sleep(0.3)
        b.press("quick")
        mid = found_both(ctx, a, b, t)
        ctx.check("the ready bar is German", a.bar_button("Accept") is not None and
                  a.bar_button("Accept").cget("text").startswith(i18n.t("Accept")), a.bar_labels())
        accept(ctx, a, mid)
        accept(ctx, b, mid)
        started_both(ctx, a, b, mid)
        wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
        ctx.check("the result is confirmed", a.matches[mid].get("status") == "confirmed", a.matches[mid].get("status"))
        ctx.note(f"status lines: {a.status_text()!r} / {b.status_text()!r}")
        t = time.time()
        ctx.wait(lambda: a.bar_button("Rematch") is not None, 15, "German result bar with Rematch")
        a.click("Rematch")
        ctx.wait(lambda: b.bar_button("No thanks") is not None or b.bar_button("Leave") is not None, 15,
                 "the offer reaches the other player")
        leave(ctx, b)
        ctx.wait(lambda: any(ev.get("state") == "declined" for ev in a.events_of("rematch", t)), 10, "declined")
        a.logout(forget=False)
        ctx.wait(lambda: a.tab.client is None, 10, "log out")
        miss = [m for m in i18n.missing() if not m.startswith("E2E")]
        ctx.check("every text shown has a German entry", not miss, miss[:30])
    finally:
        i18n.set_language(prev)


@scenario("settings_persist", "8 launcher", suites=("quick", "lobby"),
          desc="launcher settings and Online tab settings survive a restart; the speed of the last match is kept")
def settings_persist(ctx):
    import core
    stub_server(ctx)
    path = os.path.join(ctx.dir, "launcher.json")
    s = core.Settings(path)
    keys = [k for k in ("display", "internal_res", "internal_res_set", "render_scale", "input_delay", "mute",
                        "nickname", "extra_env", "language") if k in core.DEFAULTS]
    s.update(display="borderless", input_delay="2", mute=True, nickname="E2E Sue", extra_env="FOO_E2E=1")
    if "internal_res" in core.DEFAULTS:
        s["internal_res"] = "1440p"
        if "internal_res_set" in core.DEFAULTS:
            # as the Settings tab marks a click: since igpu-114 an unmarked step is not the player's choice (the
            # game gets Auto on integrated graphics, Native elsewhere), so 1440p never reached the game here
            s["internal_res_set"] = True
    else:
        s["render_scale"] = "0.75"
    if "language" in core.DEFAULTS:
        s["language"] = "de"
    s.save()
    s2 = core.Settings(path)
    ctx.check("launcher.json: every setting back after a restart", all(s2[k] == s[k] for k in keys),
              {k: s2[k] for k in keys if k != "extra_env"})
    env = s2.env_overrides()
    if "internal_res" in core.DEFAULTS:
        res_ok = env.get("PS3_INTERNAL_RES") == "1440p"
    else:
        res_ok = env.get("PS3_RENDER_SCALE") == "0.75"
    ctx.check("settings reach the game: input delay, internal resolution, nickname, extra lines",
              env.get("T5_RB_NET_DELAY") == "2" and res_ok and env.get("FOO_E2E") == "1"
              and env.get("PS3_NICKNAME") == "E2E Sue", env)
    a = ctx.player("E2E Sue", kind="stub", input_delay="1")
    b = ctx.player("E2E Tom", kind="stub")
    a.tab.strict_var.set(1)
    a.set_char("feng", send=False)
    login(ctx, a)
    login(ctx, b)
    ctx.check("the player's input delay reaches the match driver", a.tab.driver.input_delay == "1", a.tab.driver.input_delay)
    mid = queue_match(ctx, a, b, "quick")
    wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
    ctx.wait(lambda: a.tab.cfg.get("last_fps"), 10, "the last match's speed is kept")
    a.tab._save_cfg()
    a2 = ctx.player("E2E Sue", kind="stub", tag="restart", user_dir=a.user_dir)
    cfg = a2.tab.cfg
    ctx.check("online.json: server, name, character, strict, last speed back after a restart",
              cfg.get("server") == ctx.server.addr and cfg.get("name") == "E2E Sue" and cfg.get("char") == "feng"
              and cfg.get("strict") is True and cfg.get("last_fps"),
              {k: cfg.get(k) for k in ("server", "name", "char", "strict", "last_fps")})
    ctx.check("the tab shows them", a2.tab.char_var.get() == "Feng" and a2.tab.strict_var.get() == 1)


# ============================================================================== 11. opponents and characters (owner, 1.0.0)
def _play(ctx, a, b, mid, label, timeout=180):
    """Wait for this match's fight and both results, then check it like every match (fighters, sync)."""
    ok = wait_fight(ctx, mid, (a, b), timeout=timeout)
    wait_results(ctx, mid, (a, b))
    row = match_row(ctx, mid, (a, b), "confirmed", label)
    if not ok:
        for p in (a, b):
            st = p.tab.driver.df_status if p.tab.driver else None
            ctx.note(f"{label}: {p.name}'s game status {st}")
    return row


def _new_pairing(ctx, a, b, label):
    for p in ctx.players:
        leave(ctx, p)
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 60, f"{label}: both free to search")
    ctx.sleep(1)
    return queue_match(ctx, a, b, "quick")


@scenario("opponent_switch", "11 opponents and characters", game=True, suites=("game",),
          desc="A and B play a match and a rematch; A (played game) meets C (fresh game); C meets B (both played "
               "other opponents); B restarts its game and meets A again, then a rematch")
def opponent_switch(ctx, rtt=None):
    game_server(ctx)
    if rtt:
        ctx.shaper.set(rtt, rtt / 6.0, 0.5)
    a = ctx.player("E2E Ava", char="kazuya")
    b = ctx.player("E2E Bo", char="lili")
    c = ctx.player("E2E Cy", char="steve")
    for p, ch in ((a, "kazuya"), (b, "lili"), (c, "steve")):
        login(ctx, p)
        p.set_char(ch)
    mid = queue_match(ctx, a, b, "quick")
    _play(ctx, a, b, mid, "A-B match 1 (both fresh)")
    mid = rematch(ctx, a, b)
    _play(ctx, a, b, mid, "A-B rematch")
    pid_a = a.game().proc.pid
    mid = _new_pairing(ctx, a, c, "A-C")
    ctx.check("A keeps its game, C starts its first", a.game().proc.pid == pid_a and len(c.games) == 1)
    _play(ctx, a, c, mid, "A (played 2 matches) vs C (fresh game)")
    mid = _new_pairing(ctx, c, b, "C-B")
    _play(ctx, c, b, mid, "C vs B (both played other opponents)")
    for p in (c, b):
        leave(ctx, p)
    n = close_window(b)
    ctx.note(f"{b.name} closes its game between matches ({n} window(s))")
    ctx.wait(lambda: not b.game_running(), 20, "B's game closed")
    mid = _new_pairing(ctx, b, a, "B-A")
    ctx.check("B starts a fresh game, A keeps its own", len(b.games) == 2 and a.game().proc.pid == pid_a)
    _play(ctx, b, a, mid, "B (restarted, fresh) vs A (played 4 matches)")
    mid = rematch(ctx, b, a)
    _play(ctx, b, a, mid, "B-A rematch after the switch")


@scenario("rematch_char_change", "11 opponents and characters", game=True, suites=("game",),
          desc="casual rematch with a character change: P1 changes, P2 changes, both change -- each rematch starts on "
               "both PCs with the new fighters and stays in sync")
def rematch_char_change(ctx, rtt=None):
    game_server(ctx)
    if rtt:
        ctx.shaper.set(rtt, rtt / 6.0, 0.5)
    a = ctx.player("E2E Cat", char="paul")
    b = ctx.player("E2E Dov", char="nina")
    login(ctx, a)
    login(ctx, b)
    a.set_char("paul")
    b.set_char("nina")
    mid = queue_match(ctx, a, b, "quick")
    _play(ctx, a, b, mid, "match 1")
    p1, p2 = (a, b) if a.matches[mid].get("slot") == 0 else (b, a)
    for label, change in (("P1 changes (rematch)", {p1: "king"}), ("P2 changes (rematch)", {p2: "asuka"}),
                          ("both change (rematch)", {p1: "steve", p2: "hwoarang"}),
                          ("nobody changes (rematch)", {})):
        t = time.time()
        for p, key in change.items():
            ctx.wait(lambda p=p: str(p.tab.char_cb.cget("state")) == "readonly", 10, f"{p.name}: character box open")
            p.set_char(key)
        ctx.sleep(1.5)
        ctx.check(f"{label}: no character change refused", not any(p.saw_status("locked|Lobby:", t) for p in (a, b)),
                  [p.status_text() for p in (a, b)])
        want = {p: change.get(p) for p in (p1, p2)}
        mid = rematch(ctx, a, b)
        f = a.matches[mid].get("fight") or {}
        ctx.check(f"{label}: continues in the running session", a.matches[mid].get("cont"))
        ctx.check(f"{label}: the lobby sends the new fighters", (want[p1] is None or f.get("p1") == want[p1]) and
                  (want[p2] is None or f.get("p2") == want[p2]), f"fight {f.get('p1')} vs {f.get('p2')}, wanted "
                  f"{want[p1] or 'same'} vs {want[p2] or 'same'}")
        _play(ctx, a, b, mid, label)


@scenario("rematch_char_change_edge", "11 opponents and characters", game=True, suites=("game",),
          desc="rematches that move the cursor from Bruce or Kuma (the select grid's right edge) to the top row and "
               "back, on both sides (the owner's 'rematch with a character change' hang, fixed by rollback-crash)")
def rematch_char_change_edge(ctx, rtt=None):
    game_server(ctx)
    if rtt:
        ctx.shaper.set(rtt, rtt / 6.0, 0.5)
    a = ctx.player("E2E Edge1", char="bruce")
    b = ctx.player("E2E Edge2", char="kuma")
    login(ctx, a)
    login(ctx, b)
    a.set_char("bruce")
    b.set_char("kuma")
    mid = queue_match(ctx, a, b, "quick")
    _play(ctx, a, b, mid, "match 1 (Bruce vs Kuma)")
    for label, change in (("Bruce -> Raven (top row)", {a: "raven"}),
                          ("Kuma -> Feng (top row)", {b: "feng"}),
                          ("back to Kuma and Bruce", {a: "kuma", b: "bruce"}),
                          ("Kuma -> Eddy, Bruce -> Devil Jin (both to the top row)", {a: "eddy", b: "devil_jin"}),
                          ("top row -> Bruce and Kuma", {a: "bruce", b: "kuma"}),
                          ("Bruce -> Wang, Kuma -> Armor King (top row, the far ends)", {a: "wang", b: "armor_king"})):
        t = time.time()
        for p, key in change.items():
            ctx.wait(lambda p=p: str(p.tab.char_cb.cget("state")) == "readonly", 10, f"{p.name}: character box open")
            p.set_char(key)
        ctx.sleep(1.5)
        ctx.check(f"{label}: no character change refused", not any(p.saw_status("locked|Lobby:", t) for p in (a, b)),
                  [p.status_text() for p in (a, b)])
        mid = rematch(ctx, a, b)
        f = a.matches[mid].get("fight") or {}
        picks = _picks(a, b, mid)
        ctx.check(f"{label}: continues in the running session", a.matches[mid].get("cont"))
        ctx.check(f"{label}: the lobby sends the new fighters", all(picks.get(p.name) == key for p, key in change.items()),
                  f"fight {f.get('p1')} vs {f.get('p2')}, picks {picks}")
        _play(ctx, a, b, mid, label)


@scenario("ranked_same_address", "3 ranked", suites=("quick", "lobby"),
          desc="lobby-hardening: two accounts on one internet address never play ranked against each other -- the queue "
               "does not pair them and a ranked room's match is played unranked, both told (T5L_RANKED_SAME_IP=0)")
def ranked_same_address(ctx):
    stub_server(ctx, T5L_RANKED_SAME_IP=0)
    a = ctx.player("E2E Alt1", kind="stub", password="alt1-pass-1")
    b = ctx.player("E2E Alt2", kind="stub", password="alt2-pass-1")
    login(ctx, a, "register")
    login(ctx, b, "register")
    t = time.time()
    a.press("ranked")
    ctx.sleep(0.3)
    b.press("ranked")
    ctx.check("the ranked queue never pairs two accounts on one address",
              not ctx.wait(lambda: latest(a, "match_found", t), 10, fail=False))
    a.press("cancel")
    b.press("cancel")
    ctx.wait(lambda: a.action_on("ranked") and b.action_on("ranked"), 10)
    box = a.call(a.client.create_room, "E2E same address", True)
    ctx.wait(lambda: box, 10, "ranked room created")
    rid = (box.get("ok") or {}).get("id")
    ctx.wait(lambda: b.tab.tv_rooms.exists(rid), 10, "room listed")
    t = time.time()
    b.tab.tv_rooms.selection_set(rid)
    b.press("join")
    mid = found_both(ctx, a, b, t)
    ctx.check("the ranked room's match is played unranked", not a.matches[mid].get("ranked"), a.matches[mid].get("ranked"))
    ctx.check("both are told why", any(ev.get("code") == "same_address" for ev in a.events_of("notice", t)) and
              any(ev.get("code") == "same_address" for ev in b.events_of("notice", t)))


@scenario("opponent_switch_rtt", "11 opponents and characters", game=True, suites=("game",),
          desc="opponent_switch over an internet-like link: RTT 30 ms, jitter +-5 ms, 0.5% loss (the owner's 1.0.0 "
               "game had RTT 26 ms)")
def opponent_switch_rtt(ctx):
    opponent_switch(ctx, rtt=30)


@scenario("rematch_char_change_rtt", "11 opponents and characters", game=True, suites=("game",),
          desc="rematch_char_change over RTT 30 ms, jitter +-5 ms, 0.5% loss")
def rematch_char_change_rtt(ctx):
    rematch_char_change(ctx, rtt=30)


# ============================================================================== 9. character select (ingame-select)
def _need_ingame_pick():
    """The in-game select (branch ingame-select): the lobby offers it ('ingame_pick') and the test helpers that
    press the picks closed-loop on the cursor cell (tools/pick_flow_test.py) are in this tree."""
    if "ingame_pick" not in features() or not os.path.isfile(os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "pick_flow_test.py")):
        raise Skip("in-game character select is not on this branch yet (no 'ingame_pick' in the lobby's features, "
                   "no tools/pick_flow_test.py; branch ingame-select)")
    import pick_flow_test
    return pick_flow_test


class _PadGame:
    """What pick_flow_test.Picker needs from a game: its log and its pad file (PS3_PAD_FILE)."""

    def __init__(self, p):
        self.p = p
        self.pad_path = os.path.join(p.dir, "pad.txt")

    @property
    def log_path(self):
        g = self.p.game()
        return g.log_path if g is not None else None

    def log_since(self, pos):
        try:
            with open(self.log_path, "rb") as f:
                f.seek(pos)
                return f.read().decode("utf-8", "replace")
        except (OSError, TypeError):
            return ""

    def pad(self, text):
        for _ in range(100):
            try:
                with open(self.pad_path, "w") as f:
                    f.write(text)
                return
            except PermissionError:
                time.sleep(0.002)

    def press(self, buttons, hold=0.08, gap=0.17):
        self.pad(buttons)
        time.sleep(hold)
        self.pad("")
        time.sleep(gap)


def _cs_player(ctx, name, **kw):
    import re as _re
    d = os.path.join(ctx.dir, _re.sub(r"[^A-Za-z0-9_.-]", "_", name))
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "pad.txt"), "w").close()
    env = {"PS3_PAD_FILE": os.path.join(d, "pad.txt"), "T5_DF_TRACE": "1", "T5_NET_SCRIPT_FIGHT": "1"}
    env.update(kw.pop("env", {}))
    return ctx.player(name, env=env, **kw)


def _cs_match(ctx, pf, a, b, specs, label, mode="quick", again=False, expect_pick=True, prev=None):
    """One match picked on the select screen: specs = {player name: pick_flow_test scenario}
    (<char>:<lp|rp|lk|rk>, random, timeout). Checks both games fought the same fighters, what was
    asked for, no PICK MISMATCH, and the usual result evidence. Returns (match id, fighters line)."""
    if prev is not None:
        mid = _next_set_game(ctx, a, b, prev, label)          # a ranked set's next game comes by itself
    else:
        mid = rematch(ctx, a, b) if again else queue_match(ctx, a, b, mode)
    fight = a.matches[mid].get("fight") or {}
    ctx.check(f"{label}: the lobby {'offers' if expect_pick else 'does not offer'} the in-game select",
              bool(fight.get("pick")) == expect_pick, f"fight.pick {fight.get('pick')}")
    pickers = []
    for p in (a, b):
        mark = p.matches[mid].get("log_mark")
        if expect_pick:
            pk = pf.Picker(_PadGame(p), specs[p.name], mark[1] if mark else 0, time.time() + 150)
            pk.start()
            pickers.append((p, pk))
    wait_fight(ctx, mid, (a, b), timeout=200)
    for p, pk in pickers:
        pk.join(5)
        if pk.note:
            ctx.check(f"{label}: {p.name}'s pick pressed", False, pk.note)
    wait_results(ctx, mid, (a, b))
    match_row(ctx, mid, (a, b), "confirmed", label)
    lines = {}
    for p in (a, b):
        seg = "\n".join(p.log_segment(mid))
        m = pf.RE_PICKS.search(seg)
        lines[p.name] = m.groups() if m else None
        ctx.check(f"{label}: {p.name}: no PICK MISMATCH", "PICK MISMATCH" not in seg)
    ctx.check(f"{label}: both games fought the same fighters (character, costume, model)",
              lines[a.name] is not None and lines[a.name] == lines[b.name], lines)
    got = lines[a.name]
    if got and expect_pick:
        for p in (a, b):
            slot = p.matches[mid].get("slot")
            line_char = fight.get("p1") if slot == 0 else fight.get("p2")
            want = pf.expected(specs[p.name], line_char)
            have = (got[0], got[1]) if slot == 0 else (got[3], got[4])
            if want is not None:
                ctx.check(f"{label}: {p.name} (P{slot + 1}) got {want[0]} with {want[1]}", have == want, f"got {have}")
    return mid, got


def _cs_two(ctx, n1, n2, ranked=False, pick=30, **srv):
    pf = _need_ingame_pick()
    ctx.manual_pick = True                       # these scenarios press their own picks
    game_server(ctx, T5L_INGAME_PICK=pick, T5L_PLACEMENT=1, **srv)
    a = _cs_player(ctx, n1, password=f"{n1.split()[-1].lower()}-pass-1" if ranked else None, char="king")
    b = _cs_player(ctx, n2, password=f"{n2.split()[-1].lower()}-pass-1" if ranked else None, char="lili")
    login(ctx, a, "register" if ranked else "guest")
    login(ctx, b, "register" if ranked else "guest")
    a.set_char("king")
    b.set_char("lili")
    return pf, a, b


@scenario("cs_pick", "9 character select", game=True, suites=("game",), needs="ingame_pick",
          desc="both pick on the game's own select screen (Jin / Asuka); the picks are exchanged and fought")
def cs_pick(ctx):
    pf, a, b = _cs_two(ctx, "E2E Pick1", "E2E Pick2")
    _cs_match(ctx, pf, a, b, {a.name: "jin:lk", b.name: "asuka:lp"}, "pick")


def _grid_offered(p):
    """The game's select screen offered Jinpachi and the random cell (T5_NET_UNLOCKS=open, df_fight.cpp)."""
    return _log_has_line(p, r"in-game select: the select screen is live.*Jinpachi and the random cell offered")


@scenario("cs_jinpachi_random", "9 character select", game=True, suites=("game",), needs="ingame_pick",
          desc="1.1.4: a casual (quick) match offers Jinpachi and the random cell on both PCs (T5_NET_UNLOCKS=open from "
               "the lobby's match event): one picks the random cell, the other Jinpachi; the same fighters on both PCs")
def cs_jinpachi_random(ctx):
    pf, a, b = _cs_two(ctx, "E2E Jnp1", "E2E Jnp2")
    _cs_match(ctx, pf, a, b, {a.name: "rnd:lp", b.name: "jnp:lk"}, "random cell vs Jinpachi")
    for p in (a, b):
        ctx.check(f"{p.name}: the casual match's grid offers Jinpachi and the random cell", bool(_grid_offered(p)),
                  _log_has_line(p, r"in-game select: the select screen is live"))


@scenario("cs_costume", "9 character select", game=True, suites=("game",), needs="ingame_pick",
          desc="the costume is the confirm button: Xiaoyu with RK, Lili with RP, the same model on both PCs")
def cs_costume(ctx):
    pf, a, b = _cs_two(ctx, "E2E Cos1", "E2E Cos2")
    _cs_match(ctx, pf, a, b, {a.name: "xiaoyu:rk", b.name: "lili:rp"}, "costume")


@scenario("cs_mirror", "9 character select", game=True, suites=("game",), needs="ingame_pick",
          desc="a mirror match picked in the game (both Steve with Square): both PCs give the second costume to the "
               "same side and stay in sync; then both Jin with different buttons")
def cs_mirror(ctx):
    pf, a, b = _cs_two(ctx, "E2E Mir1", "E2E Mir2")
    _cs_match(ctx, pf, a, b, {a.name: "steve:lp", b.name: "steve:lp"}, "mirror, same button")
    _cs_match(ctx, pf, a, b, {a.name: "jin:lk", b.name: "jin:rp"}, "mirror, different buttons", again=True)


@scenario("cs_random", "9 character select", game=True, suites=("game",), needs="ingame_pick",
          desc="Random (Select) on the select screen: drawn on that PC, the same fighter on both PCs")
def cs_random(ctx):
    pf, a, b = _cs_two(ctx, "E2E Rnd1", "E2E Rnd2")
    _cs_match(ctx, pf, a, b, {a.name: "random", b.name: "random"}, "random")


@scenario("cs_timeout", "9 character select", game=True, suites=("game",), needs="ingame_pick",
          desc="one player picks nothing: after the pick time (10 s here, 30 s by default) the launcher's character")
def cs_timeout(ctx):
    pf, a, b = _cs_two(ctx, "E2E Late1", "E2E Late2", pick=10)
    _cs_match(ctx, pf, a, b, {a.name: "timeout", b.name: "paul:rp"}, "timeout")


@scenario("cs_rematch_select", "9 character select", game=True, suites=("game",), needs="ingame_pick",
          desc="a rematch goes back to the select screen; a new pick is fought, twice")
def cs_rematch_select(ctx):
    pf, a, b = _cs_two(ctx, "E2E Rem1", "E2E Rem2")
    _mid, f1 = _cs_match(ctx, pf, a, b, {a.name: "jin:lk", b.name: "law:lp"}, "match 1")
    _mid, f2 = _cs_match(ctx, pf, a, b, {a.name: "nina:rp", b.name: "steve:lk"}, "rematch 1", again=True)
    _mid, f3 = _cs_match(ctx, pf, a, b, {a.name: "random", b.name: "timeout"}, "rematch 2", again=True)
    ctx.check("each rematch fought its new picks", f1 != f2 and f2 != f3, [f1, f2, f3])


@scenario("cs_ranked_lock", "9 character select", game=True, suites=("game",), needs="ingame_pick",
          desc="ranked set: game 1 picked in the game; the rematches skip the select screen and keep those fighters")
def cs_ranked_lock(ctx):
    pf, a, b = _cs_two(ctx, "E2E Lock1", "E2E Lock2", ranked=True)
    mid, f1 = _cs_match(ctx, pf, a, b, {a.name: "bryan:lk", b.name: "julia:rp"}, "ranked game 1", mode="ranked")
    _mid, f2 = _cs_match(ctx, pf, a, b, {}, "ranked game 2 (locked)", again=True, expect_pick=False,
                         prev=mid if _set_of(a, mid).get("rated") else None)
    ctx.check("game 2 kept game 1's fighters (the lock)", f1 is not None and f1 == f2, [f1, f2])
    for p in (a, b):        # 1.1.4: ranked stays a fresh save's grid (T5_NET_UNLOCKS=closed)
        ctx.check(f"{p.name}: the ranked grid has no Jinpachi and no random cell", not _grid_offered(p),
                  _log_has_line(p, r"in-game select: the select screen is live"))
    prof = profile(ctx, a) or {}
    ctx.check("the history records the fighters the game fought with",
              any(h.get("you_char") in ("bryan", "julia") for h in prof.get("history", [])), prof.get("history"))


# ============================================================================== 10. ranked sets (best of 3)
# The set rules with the stub game (seconds per game): planned winners (T5_STUB_WINNERS, by side: 0 = P1),
# a window closed in game k (T5_STUB_FAIL=close, T5_STUB_FAIL_AT=k), desyncs (T5_STUB_DESYNC_AT).
def _need_bo3():
    if "ranked_sets" not in features():
        raise Skip("best-of-3 ranked sets are not on this branch yet (branch ranked-sets)")


def _bo3_pair(ctx, n1, n2, env1=None, env2=None, sets=(None, None), **srv):
    _need_bo3()
    stub_server(ctx, T5L_PLACEMENT=1, **srv)
    a = ctx.player(n1, kind="stub", password=f"{n1.split()[-1].lower()}-pass-1", env=env1, sets=sets[0])
    b = ctx.player(n2, kind="stub", password=f"{n2.split()[-1].lower()}-pass-1", env=env2, sets=sets[1])
    login(ctx, a, "register")
    login(ctx, b, "register")
    return a, b


def _stub_set(ctx, a, b, mid, label, games_max=6, timeout=150):
    """Follow a stub set until set_end: every game's result (no rating on its own), the next game started by itself.
    Returns (set_end of a, set_end of b, [(match id, status, set number, continued)])."""
    t0 = min(p.matches.get(mid, {}).get("started") or time.time() for p in (a, b))   # (not before this set began: the last set's set_end can be a moment old)
    seen = []
    for _ in range(games_max):
        wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
        m = a.matches.get(mid, {})
        seen.append((mid, m.get("status"), (m.get("set_start") or {}).get("number"), m.get("cont")))
        if ctx.wait(lambda: a.events_of("set_end", t0), 2.0):
            break
        since = max(p.matches[mid].get("result") or 0 for p in (a, b)) - 0.5
        if not ctx.wait(lambda: latest(a, "match_start", since) and latest(b, "match_start", since), 30):
            break
        mid = latest(a, "match_start", since)["match"]
    ctx.wait(lambda: a.events_of("set_end", t0) and b.events_of("set_end", t0), timeout, f"{label}: the set ends")
    ctx.note(f"{label}: games {seen}")
    ea, eb = latest(a, "set_end", t0) or {}, latest(b, "set_end", t0) or {}
    if ea.get("rated") and (ea.get("rating") or {}).get("delta"):
        _rated_once(ctx, a, b, [x[0] for x in seen], (ea, eb), label)
    return ea, eb, seen


def _rating_once(ctx, a, b, ea, eb, label):
    for p, e in ((a, ea), (b, eb)):
        d = (e.get("rating") or {}).get("delta")
        ctx.check(f"{label}: {p.name}'s rating changed once, at the end", e.get("rated") and d not in (None, 0), d)


@scenario("bo3_2_0", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="ranked set won 2-0: two games, the second by itself after the countdown, the set ends, rated once")
def bo3_2_0(ctx):
    w = {"T5_STUB_WINNERS": "0,0,0"}
    a, b = _bo3_pair(ctx, "E2E Ann0", "E2E Bea0", w, w)
    mid = queue_match(ctx, a, b, "ranked")
    ea, eb, seen = _stub_set(ctx, a, b, mid, "2-0 set")
    p1 = a if a.matches[mid].get("slot") == 0 else b
    e1 = ea if p1 is a else eb
    ctx.check("2-0 for P1 in two games, status confirmed", e1.get("wins") == [2, 0] and e1.get("games") == 2 and
              e1.get("result") == "win" and e1.get("status") == "confirmed", e1)
    ctx.check("game 2 continued in the running games", len(seen) == 2 and seen[1][3] and seen[1][2] == 2, seen)
    _rating_once(ctx, a, b, ea, eb, "2-0 set")
    prof = profile(ctx, a) or {}
    ctx.check("profile: one ranked set, its two games in the history", prof.get("ranked_games") == 1 and
              len([h for h in prof.get("history", []) if h.get("set")]) == 2, f"ranked_games {prof.get('ranked_games')}, "
              f"history {len(prof.get('history', []))}, sets {len(prof.get('sets') or [])}")


@scenario("bo3_2_1", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="ranked set won 2-1: P1, P2, P1 -- three games, rated once")
def bo3_2_1(ctx):
    w = {"T5_STUB_WINNERS": "0,1,0"}
    a, b = _bo3_pair(ctx, "E2E Ann1", "E2E Bea1", w, w)
    mid = queue_match(ctx, a, b, "ranked")
    ea, eb, seen = _stub_set(ctx, a, b, mid, "2-1 set")
    p1 = a if a.matches[mid].get("slot") == 0 else b
    e1 = ea if p1 is a else eb
    ctx.check("2-1 for P1 in three games", e1.get("wins") == [2, 1] and e1.get("games") == 3 and e1.get("result") == "win",
              e1)
    _rating_once(ctx, a, b, ea, eb, "2-1 set")


def _bo3_quit(ctx, k):
    w = {"T5_STUB_WINNERS": "0,1,0"}
    a, b = _bo3_pair(ctx, f"E2E Qa{k}", f"E2E Qb{k}", w, dict(w, T5_STUB_FAIL="close", T5_STUB_FAIL_AT=str(k)))
    mid = queue_match(ctx, a, b, "ranked")
    ea, eb, seen = _stub_set(ctx, a, b, mid, f"quit in game {k}")
    ctx.check(f"a quit in game {k}: the quitter loses the set at once (forfeit), whatever the score",
              eb.get("result") == "loss" and ea.get("result") == "win" and eb.get("status") == "forfeit",
              f"{b.name}: {eb.get('result')} {eb.get('status')} {eb.get('wins')}")
    ctx.check(f"the set ended in game {k}", len(seen) == k, seen)
    hist = [h for _m, h in b.tab.driver.history]
    ctx.check("the quitter's launcher reported 'quit'", hist and hist[-1].get("source") == "quit", hist[-1:] if hist else hist)
    _rating_once(ctx, a, b, ea, eb, f"quit in game {k}")


@scenario("bo3_quit_g1", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="the window closed in game 1 of a ranked set: the set is lost at once")
def bo3_quit_g1(ctx):
    _bo3_quit(ctx, 1)


@scenario("bo3_quit_g2", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="the window closed in game 2 of a ranked set (1-0): the set is lost at once")
def bo3_quit_g2(ctx):
    _bo3_quit(ctx, 2)


@scenario("bo3_quit_g3", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="the window closed in game 3 of a ranked set (1-1): the set is lost at once")
def bo3_quit_g3(ctx):
    _bo3_quit(ctx, 3)


@scenario("bo3_leave_set", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="Leave set between two games (after game 1 counted) loses the set; queueing mid-set is refused")
def bo3_leave_set(ctx):
    w = {"T5_STUB_WINNERS": "0,1,0"}
    a, b = _bo3_pair(ctx, "E2E Lea1", "E2E Lea2", w, w, T5L_SET_NEXT_SECONDS=12)
    t0 = time.time()
    mid = queue_match(ctx, a, b, "ranked")
    wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
    ctx.wait(lambda: b.bar_button("Leave set") is not None, 10, "Leave set offered during the countdown")
    box = b.call(b.client.ranked_match)
    ctx.wait(lambda: box, 10)
    ctx.check("queueing between two games of a set is refused", "err" in box or b.saw_status("set", t0), b.status_text())
    t = time.time()
    b.answer_yes_no = True
    b.click("Leave set")
    ctx.wait(lambda: a.events_of("set_end", t) and b.events_of("set_end", t), 15, "Leave set ends the set")
    eb, ea = latest(b, "set_end", t) or {}, latest(a, "set_end", t) or {}
    ctx.check("leaving after a counted game loses the set", eb.get("result") == "loss" and ea.get("result") == "win"
              and eb.get("status") == "forfeit", f"{eb.get('result')} {eb.get('status')} {eb.get('wins')}")
    ctx.check("no next game starts", not ctx.wait(lambda: latest(a, "match_start", t), 14, fail=False))
    _rating_once(ctx, a, b, ea, eb, "left set")


@scenario("bo3_desync_replay", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="a desynced game is played again (same number, a new connection); three desyncs void the set")
def bo3_desync_replay(ctx):
    w = {"T5_STUB_WINNERS": "0,0,0,0"}
    a, b = _bo3_pair(ctx, "E2E Dsa", "E2E Dsb", w, dict(w, T5_STUB_DESYNC_AT="1"))
    mid = queue_match(ctx, a, b, "ranked")
    ea, eb, seen = _stub_set(ctx, a, b, mid, "one desync")
    ctx.check("game 1 voided as a desync, replayed as game 1 over a new connection, then 2-0",
              len(seen) == 3 and seen[0][1] == "void" and seen[1][2] == 1 and not seen[1][3] and seen[2][2] == 2, seen)
    ctx.check("the set is decided and rated", ea.get("rated") and ea.get("status") == "confirmed" and
              (ea.get("rating") or {}).get("delta"), ea)
    # every game desyncs: after the third, the set is void
    for p in (a, b):
        leave(ctx, p)
    ctx.wait(lambda: a.action_on("ranked") and b.action_on("ranked"), 30, "free for the next set")
    b.app.settings["extra_env"] += "\nT5_STUB_DESYNC=1"
    if b.game_running():
        b.game().stop()                    # the next game of B starts with the new setting
    ctx.wait(lambda: not b.game_running(), 10)
    ctx.server.env["T5L_PAIR_COOLDOWN"] = 0
    mid = queue_match(ctx, a, b, "ranked")
    ea, eb, seen = _stub_set(ctx, a, b, mid, "three desyncs", games_max=5)
    ctx.check("three desyncs in one set: the set is void, no rating change",
              ea.get("status") == "void" and not (ea.get("rating") or {}).get("delta"),
              f"{ea.get('status')} {ea.get('outcome_reason')} games {seen}")


# 1.1.9: away from a ranked set (docs/RANKED.md "Away from a set"): a launcher killed between two games and started
# again within T5L_SET_AWAY_SECONDS (the real 90 s) -> the set goes on; killed for good -> the leaver loses the set,
# the remaining player wins it and gets the points.
def _kill_launcher(ctx, p):
    """The launcher process dies (Task Manager, a crash): its lobby connection breaks without a logout, its game goes
    with it, nothing of it logs in again. (The harness's players are tabs in one process: the tab is closed once its
    connection is gone, so no goodbye of it reaches the server -- as with a killed process.)"""
    c = p.client
    c.reconnect_window = 0
    p.tab._start_relogin = lambda *a, **k: None
    c._loop.call_soon_threadsafe(c._writer.transport.abort)
    ctx.wait(lambda: not c.connected, 10, f"{p.name}: the lobby connection is gone")
    p.close()
    ctx.note(f"{p.name}: launcher killed (connection aborted, no logout, its game stopped)")


def _start_again(ctx, p, env):
    """The player starts the launcher again: a new Online tab on the same per-user folder logs in with the saved
    login (as after a restart)."""
    p2 = ctx.player(p.name, kind="stub", password=p.password, env=env, tag=f"again{len(ctx.players)}",
                    user_dir=p.user_dir)
    p2.tab.try_saved_login()
    ctx.wait(lambda: p2.logged_in(), 20, f"{p.name}: the restarted launcher logs in with the saved login")
    return p2


@scenario("bo3_away_back", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="1.1.9: game 1 won 3-0, the winner's launcher is killed between the games and started again 10 s later "
               "(within the 90 s): the set goes on (same set, score, sides), the other player is told the time left; "
               "then the launcher is closed (logout) in the next game and comes back too")
def bo3_away_back(ctx):
    w = {"T5_STUB_WINNERS": "0,0,0,0,0"}
    a, b = _bo3_pair(ctx, "E2E Awa1", "E2E Awa2", w, w, T5L_SET_NEXT_SECONDS=8)
    mid = queue_match(ctx, a, b, "ranked")
    sid = _set_of(a, mid).get("id")
    wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
    win, stay = (a, b) if a.matches[mid].get("slot") == 0 else (b, a)
    slot = win.matches[mid].get("slot")
    ctx.check("game 1: P1 won, the set goes on (1-0)", (_set_of(win, mid).get("wins") or [0, 0])[0] == 1,
              _set_of(win, mid))
    t_kill = time.time()
    _kill_launcher(ctx, win)
    ctx.wait(lambda: stay.saw_status(re.escape(win.name) + r" is reconnecting -- 90 s left", t_kill), 10,
             f"{stay.name}: told that {win.name} is reconnecting, 90 s left (status line)")
    ctx.sleep(10)
    ctx.check("10 s later: no set_end, no new game", not stay.events_of("set_end", t_kill) and
              not latest(stay, "match_start", t_kill + 0.1), "")
    t_back = time.time()
    win2 = _start_again(ctx, win, w)
    ctx.wait(lambda: win2.saw_status(r"you are back in the ranked set \(1-0\)", t_back), 10,
             f"{win.name}: told it is back in the set (1-0)")
    ctx.wait(lambda: stay.saw_status(re.escape(win.name) + r" is back; the set goes on", t_back), 10,
             f"{stay.name}: told that {win.name} is back")
    ok = ctx.wait(lambda: latest(win2, "match_start", t_back) and latest(stay, "match_start", t_back), 40,
                  "the set's next game starts")
    if not ok:
        raise Abort("the set did not go on")
    mid2 = latest(win2, "match_start", t_back)["match"]
    s2 = _set_of(win2, mid2)
    ctx.check("the same set, game 2, the same score and sides", s2.get("id") == sid and s2.get("number") == 2 and
              (s2.get("wins") or [0, 0])[slot] == 1 and win2.matches[mid2].get("slot") == slot,
              f"set {s2.get('id')} (was {sid}) game {s2.get('number')} wins {s2.get('wins')} slot "
              f"{win2.matches[mid2].get('slot')} (was {slot})")
    ctx.check("game 2 over a new connection (the restarted launcher's new game)", not win2.matches[mid2].get("cont"),
              win2.matches[mid2].get("cont"))
    # game 2 has started (match_start), its fight not yet: the launcher's window is closed (a logout), and started
    # again -- the 2026-10-28 case (game 2 continued in the running games when the launcher closed)
    ctx.sleep(0.3)
    t_close = time.time()
    win2.close()
    ctx.note(f"{win.name}: launcher closed (window) in game 2")
    rs = None
    if ctx.wait(lambda: stay.matches.get(mid2, {}).get("status"), 20, "game 2 ends for the other player"):
        rs = stay.matches[mid2]
    ctx.note(f"game 2 for {stay.name}: {rs and (rs.get('status'), rs.get('reason'), rs.get('blame'))}")
    if stay.events_of("set_end", t_close):
        e = latest(stay, "set_end", t_close)
        ctx.check("closing the launcher in game 2 did not end the set", False,
                  f"{e.get('status')} {e.get('outcome_reason')} {e.get('result')}")
        return
    ctx.check("game 2 left before its fight: not played (void, set_restart, no blame)",
              rs is not None and rs.get("status") == "void" and rs.get("reason") == "set_restart" and not rs.get("blame"),
              rs and f"{rs.get('status')} {rs.get('reason')} {rs.get('blame')}")
    ctx.wait(lambda: stay.saw_status(re.escape(win.name) + r" is reconnecting", t_close), 10,
             f"{stay.name}: told again that {win.name} is reconnecting")
    ctx.sleep(5)
    t_back = time.time()
    win3 = _start_again(ctx, win, w)
    ok = ctx.wait(lambda: latest(win3, "match_start", t_back) and latest(stay, "match_start", t_back), 40,
                  "the set's game 2 starts again")
    if not ok:
        raise Abort("the set did not go on after the second return")
    mid3 = latest(win3, "match_start", t_back)["match"]
    ctx.check("again the same set, game 2, the same side", _set_of(win3, mid3).get("id") == sid and
              _set_of(win3, mid3).get("number") == 2 and win3.matches[mid3].get("slot") == slot, _set_of(win3, mid3))
    t0 = time.time()
    wait_results(ctx, mid3, (win3, stay), STUB_MATCH_SECONDS)
    ctx.wait(lambda: win3.events_of("set_end", t0 - 5) and stay.events_of("set_end", t0 - 5), 30, "the set ends")
    ew, es = latest(win3, "set_end", t0 - 5) or {}, latest(stay, "set_end", t0 - 5) or {}
    ctx.check(f"{win.name} won the set 2-0 (confirmed), rated once", ew.get("result") == "win" and
              ew.get("wins") == [2, 0] and ew.get("status") == "confirmed" and (ew.get("rating") or {}).get("delta", 0) > 0,
              f"{ew.get('result')} {ew.get('wins')} {ew.get('status')} {(ew.get('rating') or {}).get('delta')}")
    ctx.check(f"{stay.name} lost it", es.get("result") == "loss" and (es.get("rating") or {}).get("delta", 0) < 0,
              f"{es.get('result')} {(es.get('rating') or {}).get('delta')}")
    prof = profile(ctx, win3) or {}
    ctx.check("the profile: one ranked set, won, the rating of the set's end",
              prof.get("ranked_games") == 1 and (prof.get("record") or [0])[0] == 1 and
              prof.get("rating") == round((ew.get("rating") or {}).get("after", {}).get("r", -1)),
              f"ranked {prof.get('ranked_games')} record {prof.get('record')} rating {prof.get('rating')}")


@scenario("bo3_away_gone", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="1.1.9: game 1 won 3-0, the winner's launcher is killed between the games and not started again: "
               "after the 90 s the other player wins the set and gets the points; the history says who did not come "
               "back; the leaver's next login reads the new rating")
def bo3_away_gone(ctx):
    w = {"T5_STUB_WINNERS": "0,0,0"}
    a, b = _bo3_pair(ctx, "E2E Gon1", "E2E Gon2", w, w)
    mid = queue_match(ctx, a, b, "ranked")
    wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
    win, stay = (a, b) if a.matches[mid].get("slot") == 0 else (b, a)
    r0 = (profile(ctx, stay) or {}).get("rating")
    t_kill = time.time()
    _kill_launcher(ctx, win)
    ok = ctx.wait(lambda: stay.events_of("set_end", t_kill), 90 + 30, "the set ends after the away window")
    e = latest(stay, "set_end", t_kill) or {}
    took = time.time() - t_kill
    ctx.check("ended after about 90 s (T5L_SET_AWAY_SECONDS)", ok and 85 <= took <= 110, f"{took:.0f} s")
    ctx.check(f"{stay.name} won the set (forfeit, no_return) and got the points",
              e.get("result") == "win" and e.get("status") == "forfeit" and e.get("outcome_reason") == "no_return"
              and (e.get("rating") or {}).get("delta", 0) > 0,
              f"{e.get('result')} {e.get('status')} {e.get('outcome_reason')} {(e.get('rating') or {}).get('delta')}")
    left = [n.get("left") for n in stay.events_of("notice", t_kill)
            if n.get("code") in ("opponent_dropped", "opponent_away")]
    ctx.check("the time left was told: 90, 60, 30, 10 s", left == [90, 60, 30, 10], left)
    ctx.check(f"{stay.name}'s status line: the opponent did not come back within 90 s",
              stay.saw_status(r"did not come back within 90 s", t_kill), stay.status_text())
    prof = profile(ctx, stay) or {}
    ctx.check(f"{stay.name}'s profile: the rating went up", prof.get("rating", 0) > (r0 or 0),
              f"{r0} -> {prof.get('rating')}")
    h = [x for x in prof.get("history", []) if x.get("set")]
    ctx.check("the history row's set: won, the opponent did not come back",
              bool(h) and h[0]["set"].get("reason") == "no_return" and h[0]["set"].get("by") == "opponent",
              h[0]["set"] if h else h)
    t_back = time.time()
    win2 = _start_again(ctx, win, w)
    me = win2.me or {}
    p2 = profile(ctx, win2) or {}
    ctx.check(f"{win.name} logs in later: the database's rating, no set",
              me.get("rating") == p2.get("rating") and not latest(win2, "match_start", t_back),
              f"login {me.get('rating')} profile {p2.get('rating')}")
    h = [x for x in p2.get("history", []) if x.get("set")]
    ctx.check(f"{win.name}'s history: set lost, did not come back",
              bool(h) and h[0]["set"].get("result") == "loss" and h[0]["set"].get("by") == "you",
              h[0]["set"] if h else h)


def _away_pair_real(ctx, n1, n2):
    """Two real games (bot players), a ranked set planned A, A (A wins both games)."""
    _need_bo3()
    game_server(ctx, T5L_PLACEMENT=1)
    a = ctx.player(n1, password=f"{n1.split()[-1].lower()}-pass-1", char="jin", bot=True)
    b = ctx.player(n2, password=f"{n2.split()[-1].lower()}-pass-1", char="lili", bot=True)
    login(ctx, a, "register")
    login(ctx, b, "register")
    a.set_char("jin")
    b.set_char("lili")
    ctx.plan = (a, b, ["AA"])
    return a, b


def _start_again_real(ctx, p, char):
    """The player starts the launcher (and with it a new game) again: a new Online tab on the same per-user folder
    logs in with the saved login; it takes p's place in the set's plan."""
    p2 = ctx.player(p.name, password=p.password, char=char, bot=True, tag=f"again{len(ctx.players)}",
                    user_dir=p.user_dir)
    p2.tab.try_saved_login()
    ctx.wait(lambda: p2.logged_in(), 20, f"{p.name}: the restarted launcher logs in with the saved login")
    pa, pb, seq = ctx.plan
    ctx.plan = (p2 if pa is p else pa, p2 if pb is p else pb, seq)
    return p2


@scenario("bo3_away_back_game", "10 ranked sets (bo3)", game=True, suites=("game",), needs="bo3",
          desc="1.1.9, real games: game 1 won by A, A's launcher (and game) is killed between the games and started "
               "again 10 s later (within the 90 s): the set goes on with the same set, score and sides in a new game "
               "process; A wins game 2 and the set 2-0, rated once")
def bo3_away_back_game(ctx):
    a, b = _away_pair_real(ctx, "E2E Awg1", "E2E Awg2")
    mid = queue_match(ctx, a, b, "ranked")
    sid = _set_of(a, mid).get("id")
    slot = a.matches[mid].get("slot")
    _set_game(ctx, a, b, mid, "game 1")
    ctx.check("game 1: A won, the set goes on (1-0)", (_set_of(a, mid).get("wins") or [0, 0])[slot] == 1,
              _set_of(a, mid))
    t_kill = time.time()
    _kill_launcher(ctx, a)
    ctx.wait(lambda: b.saw_status(re.escape(a.name) + r" is reconnecting -- 90 s left", t_kill), 10,
             f"{b.name}: told that {a.name} is reconnecting, 90 s left (status line)")
    ctx.sleep(10)
    ctx.check("10 s later: no set_end, no new game", not b.events_of("set_end", t_kill) and
              not latest(b, "match_start", t_kill + 0.1), "")
    t_back = time.time()
    a2 = _start_again_real(ctx, a, "jin")
    ctx.wait(lambda: a2.saw_status(r"you are back in the ranked set \(1-0\)", t_back), 15,
             f"{a.name}: told it is back in the set (1-0)")
    ok = ctx.wait(lambda: latest(a2, "match_start", t_back) and latest(b, "match_start", t_back), 60,
                  "the set's next game starts")
    if not ok:
        raise Abort("the set did not go on")
    mid2 = latest(a2, "match_start", t_back)["match"]
    s2 = _set_of(a2, mid2)
    ctx.check("the same set, game 2, the same score and sides", s2.get("id") == sid and s2.get("number") == 2 and
              (s2.get("wins") or [0, 0])[slot] == 1 and a2.matches[mid2].get("slot") == slot,
              f"set {s2.get('id')} (was {sid}) game {s2.get('number')} wins {s2.get('wins')} slot "
              f"{a2.matches[mid2].get('slot')} (was {slot})")
    ctx.check("game 2 over a new connection (the restarted launcher's new game)", not a2.matches[mid2].get("cont"),
              a2.matches[mid2].get("cont"))
    ctx.check("the same characters", _picks(a2, b, mid2) == {a.name: "jin", b.name: "lili"}, _picks(a2, b, mid2))
    t0 = time.time()
    _set_game(ctx, a2, b, mid2, "game 2")
    ctx.wait(lambda: a2.events_of("set_end", t0 - 5) and b.events_of("set_end", t0 - 5), 30, "the set ends")
    ea, eb = latest(a2, "set_end", t0 - 5) or {}, latest(b, "set_end", t0 - 5) or {}
    ctx.check(f"{a.name} won the set 2-0 (confirmed), rated once", ea.get("result") == "win" and
              ea.get("status") == "confirmed" and sorted(ea.get("wins") or []) == [0, 2] and
              (ea.get("rating") or {}).get("delta", 0) > 0,
              f"{ea.get('result')} {ea.get('wins')} {ea.get('status')} {(ea.get('rating') or {}).get('delta')}")
    ctx.check(f"{b.name} lost it", eb.get("result") == "loss" and (eb.get("rating") or {}).get("delta", 0) < 0,
              f"{eb.get('result')} {(eb.get('rating') or {}).get('delta')}")


@scenario("bo3_away_gone_game", "10 ranked sets (bo3)", game=True, suites=("game",), needs="bo3",
          desc="1.1.9, real games: game 1 won by A, A's launcher (and game) is killed between the games and not "
               "started again: after the 90 s B wins the set (forfeit, no_return) and gets the points; B's game "
               "is still running")
def bo3_away_gone_game(ctx):
    a, b = _away_pair_real(ctx, "E2E Gog1", "E2E Gog2")
    mid = queue_match(ctx, a, b, "ranked")
    _set_game(ctx, a, b, mid, "game 1")
    r0 = (profile(ctx, b) or {}).get("rating")
    t_kill = time.time()
    _kill_launcher(ctx, a)
    ok = ctx.wait(lambda: b.events_of("set_end", t_kill), 90 + 30, "the set ends after the away window")
    e = latest(b, "set_end", t_kill) or {}
    took = time.time() - t_kill
    ctx.check("ended after about 90 s (T5L_SET_AWAY_SECONDS)", ok and 85 <= took <= 110, f"{took:.0f} s")
    ctx.check(f"{b.name} won the set (forfeit, no_return) and got the points",
              e.get("result") == "win" and e.get("status") == "forfeit" and e.get("outcome_reason") == "no_return"
              and (e.get("rating") or {}).get("delta", 0) > 0,
              f"{e.get('result')} {e.get('status')} {e.get('outcome_reason')} {(e.get('rating') or {}).get('delta')}")
    ctx.check(f"{b.name}'s status line: the opponent did not come back within 90 s",
              b.saw_status(r"did not come back within 90 s", t_kill), b.status_text())
    prof = profile(ctx, b) or {}
    ctx.check(f"{b.name}'s profile: the rating went up", prof.get("rating", 0) > (r0 or 0),
              f"{r0} -> {prof.get('rating')}")
    ctx.check(f"{b.name}'s game survived the wait (no crash)", b.game_running() or game_exit_code(b) in (0, None),
              f"running {b.game_running()} exit {game_exit_code(b)}")


@scenario("bo3_rating_once", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="the rating changes only once per set: the profile's rating stays after games 1 and 2 and moves at the end")
def bo3_rating_once(ctx):
    w = {"T5_STUB_WINNERS": "0,1,0", "T5_STUB_SECONDS": "6"}
    a, b = _bo3_pair(ctx, "E2E Ro1", "E2E Ro2", w, w)
    r0 = (profile(ctx, a) or {}).get("rating")
    mid = queue_match(ctx, a, b, "ranked")
    t0 = time.time()
    seen = []
    for _ in range(3):
        wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
        if a.events_of("set_end", t0):
            break
        seen.append((profile(ctx, a) or {}).get("rating"))
        since = a.matches[mid]["result"] - 0.5
        if not ctx.wait(lambda: latest(a, "match_start", since), 30):
            break
        mid = latest(a, "match_start", since)["match"]
    ctx.wait(lambda: a.events_of("set_end", t0), 30, "the set ends")
    r1 = (profile(ctx, a) or {}).get("rating")
    ctx.check("the profile rating did not move during the set", all(r == r0 for r in seen), f"{r0} -> {seen}")
    ctx.check("... and moved once at its end", r1 != r0, f"{r0} -> {r1}")


@scenario("bo3_ranked_room", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="a ranked room plays a best-of-3 set (2-0 for P2)")
def bo3_ranked_room(ctx):
    w = {"T5_STUB_WINNERS": "1,1"}
    a, b = _bo3_pair(ctx, "E2E Rr1", "E2E Rr2", w, w)
    box = a.call(a.client.create_room, "E2E ranked set room", True)
    ctx.wait(lambda: box, 10, "ranked room created")
    rid = (box.get("ok") or {}).get("id")
    ctx.wait(lambda: b.tab.tv_rooms.exists(rid), 10, "room listed")
    t = time.time()
    b.tab.tv_rooms.selection_set(rid)
    b.press("join")
    mid = found_both(ctx, a, b, t)
    accept(ctx, a, mid)
    accept(ctx, b, mid)
    ea, eb, seen = _stub_set(ctx, a, b, mid, "room set")
    p2 = a if a.matches[mid].get("slot") == 1 else b
    e2 = ea if p2 is a else eb
    ctx.check("2-0 for P2, rated", e2.get("result") == "win" and e2.get("wins") == [2, 0] and e2.get("rated"), e2)
    _rating_once(ctx, a, b, ea, eb, "room set")


@scenario("bo3_old_client", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc='an old (1.0.0-protocol, "sets": false) client: its ranked matches are rated per game, with a rematch vote')
def bo3_old_client(ctx):
    a, b = _bo3_pair(ctx, "E2E New", "E2E Legacy", None, None, sets=(None, False))
    mid = queue_match(ctx, a, b, "ranked")
    ctx.check("no rated set with an old client", not _set_of(a, mid).get("rated"), _set_of(a, mid))
    wait_results(ctx, mid, (a, b), STUB_MATCH_SECONDS)
    ctx.check("the game is rated on its own", all((p.matches[mid].get("rating") or {}).get("delta") for p in (a, b)),
              [p.matches[mid].get("rating") for p in (a, b)])
    ctx.wait(lambda: a.bar_button("Rematch") is not None and b.bar_button("Rematch") is not None, 15,
             "a rematch vote (no countdown)")
    mid2 = rematch(ctx, a, b)
    wait_results(ctx, mid2, (a, b), STUB_MATCH_SECONDS)
    ctx.check("the rematch is rated on its own too", all((p.matches[mid2].get("rating") or {}).get("delta") for p in (a, b)))


@scenario("bo3_pair_cap", "10 ranked sets (bo3)", suites=("quick", "lobby"), needs="bo3",
          desc="the anti win-trading cap counts sets: with cap 1, the rematch after a set is casual and both are told")
def bo3_pair_cap(ctx):
    w = {"T5_STUB_WINNERS": "0,0"}
    a, b = _bo3_pair(ctx, "E2E Cap1", "E2E Cap2", w, w, T5L_PAIR_CAP=1)
    mid = queue_match(ctx, a, b, "ranked")
    _stub_set(ctx, a, b, mid, "set 1")
    t = time.time()
    ctx.wait(lambda: a.bar_button("Rematch") is not None and b.bar_button("Rematch") is not None, 15, "Rematch after the set")
    mid2 = rematch(ctx, a, b)
    ctx.check("the next set is casual (pair cap)", not a.matches[mid2].get("ranked") and not _set_of(a, mid2).get("rated"),
              _set_of(a, mid2))
    ctx.check("both were told why", any(ev.get("code") == "pair_cap" for ev in a.events_of("notice", t)) and
              any(ev.get("code") == "pair_cap" for ev in b.events_of("notice", t)))


# ============================================================================== 12. 1.1.2
def _log_has_line(p, pattern):
    rx = re.compile(pattern)
    return next((ln for ln in log_lines(p) if rx.search(ln)), None)


def _two_matches(ctx, a, b, label, rematches=1):
    """A quick match and `rematches` rematches in the running games; every one confirmed and in sync."""
    mid = queue_match(ctx, a, b, "quick")
    rows = []
    for k in range(rematches + 1):
        if k:
            mid = rematch(ctx, a, b)
        if not wait_fight(ctx, mid, (a, b), timeout=150):
            raise Abort("no fight")
        wait_results(ctx, mid, (a, b))
        row = match_row(ctx, mid, (a, b), "confirmed", label + (f", rematch {k}" if k else ""))
        fps_check(ctx, row, (a, b))
        rows.append(row)
    return rows


@scenario("net_training_online", "12 1.1.2", game=True, suites=("game", "net"),
          desc="training overlay online (Settings: also online, own inputs) on one side only: the overlay reads "
               "guest memory only, so the match stays in sync; a match and a rematch")
def net_training_online(ctx):
    if "training_online" not in core.DEFAULTS:
        raise Skip("no training overlay setting in this launcher (training-overlay, 1.1.2)")
    game_server(ctx)
    a = ctx.player("E2E TrainOn")
    b = ctx.player("E2E TrainOff")
    a.app.settings.update(training="frames", training_online=True)
    b.app.settings.update(training="frames", training_online=False)
    for p in (a, b):
        p.app.settings.save()
    login(ctx, a)
    login(ctx, b)
    mid = queue_match(ctx, a, b, "quick")
    if not wait_fight(ctx, mid, (a, b), timeout=150):
        raise Abort("no fight")
    la, lb = _log_has_line(a, r"\[training\] overlay: .*online: own inputs"), _log_has_line(b, r"online: own inputs")
    ctx.check("the overlay is on online in one game only", la is not None and lb is None,
              f"{a.name}: {la!r}; {b.name}: {lb!r}")
    wait_results(ctx, mid, (a, b))
    row = match_row(ctx, mid, (a, b), "confirmed", "training overlay on one side")
    fps_check(ctx, row, (a, b))
    mid = rematch(ctx, a, b)
    if wait_fight(ctx, mid, (a, b), timeout=150):
        wait_results(ctx, mid, (a, b))
        match_row(ctx, mid, (a, b), "confirmed", "training overlay on one side, rematch")


@scenario("net_power_saving", "12 1.1.2", game=True, suites=("game", "net"),
          desc="power saving (PS3_LAPTOP=1: fewer worker threads, no spinning waits) on one side only, off on the "
               "other: in sync, a match and a rematch")
def net_power_saving(ctx):
    if "power_saving" not in core.DEFAULTS:
        raise Skip("no power saving setting in this launcher (laptop-power-saving, 1.1.2)")
    game_server(ctx)
    a = ctx.player("E2E Laptop")
    b = ctx.player("E2E Desktop")
    a.app.settings["power_saving"] = "on"
    b.app.settings["power_saving"] = "off"
    for p in (a, b):
        p.app.settings.save()
    login(ctx, a)
    login(ctx, b)
    mid = queue_match(ctx, a, b, "quick")
    if not wait_fight(ctx, mid, (a, b), timeout=150):
        raise Abort("no fight")
    la = _log_has_line(a, r"\[sched\] power saving on \(PS3_LAPTOP=1")
    lb = _log_has_line(b, r"\[sched\] power saving off \(PS3_LAPTOP=0")
    ctx.check("power saving on in one game (PS3_LAPTOP=1), off in the other (PS3_LAPTOP=0)", la and lb,
              f"{a.name}: {la!r}; {b.name}: {lb!r}")
    wait_results(ctx, mid, (a, b))
    row = match_row(ctx, mid, (a, b), "confirmed", "power saving on one side")
    fps_check(ctx, row, (a, b))
    mid = rematch(ctx, a, b)
    if wait_fight(ctx, mid, (a, b), timeout=150):
        wait_results(ctx, mid, (a, b))
        row = match_row(ctx, mid, (a, b), "confirmed", "power saving on one side, rematch")
        fps_check(ctx, row, (a, b))


@scenario("friends_invite", "12 1.1.2", game=True, suites=("game",),
          desc="friends on the Online tab: A asks B by account name, B accepts the request, A invites B to a casual "
               "match, B declines once, then accepts with one click: a real match, confirmed")
def friends_invite(ctx):
    # (T5L_INVITE_RETRY_SECONDS, security review 2: after a declined invite the same two wait 30 s by default)
    game_server(ctx, T5L_INVITE_RETRY_SECONDS=5)
    a = ctx.player("E2E Fran", password="fran-pass-1")
    b = ctx.player("E2E Finn", password="finn-pass-1")
    login(ctx, a, "register")
    login(ctx, b, "register")
    if not hasattr(a.tab, "do_invite"):
        raise Skip("no friends on this Online tab (social, 1.1.2)")
    ctx.wait(lambda: a.tab._friends_ok() and b.tab._friends_ok(), 15, "the Friends page is on for both (accounts)")
    a.tab.friend_name_var.set(b.name)
    a.tab.do_add_friend()
    ctx.wait(lambda: b.tab.tv_requests.exists(f"in:{a.name}"), 20, f"{b.name} sees {a.name}'s friend request")
    b.tab.tv_requests.selection_set(f"in:{a.name}")
    b.tab.do_friend_answer(True)
    fid = f"f:{b.name}"
    ctx.wait(lambda: a.tab.tv_friends.exists(fid) and (a.tab.friend_rows.get(fid) or {}).get("invite") == "ok", 20,
             f"{a.name} has {b.name} as a friend, online and free to invite")
    ctx.check(f"{b.name} has {a.name} as a friend too", b.tab.tv_friends.exists(f"f:{a.name}"))
    # an invite declined
    t = time.time()
    a.tab.tv_friends.selection_set(fid)
    a.tab.do_invite("casual")
    ctx.wait(lambda: b.bar_button("Decline") is not None, 20, f"{b.name} gets the invite (Accept / Decline in the bar)")
    ctx.check("the invite names the friend", b.saw_status(re.escape(a.name) + r".*invites you to a casual match", t),
              b.status_text())
    b.click("Decline")
    ctx.wait(lambda: any(e.get("state") == "declined" for e in a.events_of("invite_update", t)), 15,
             f"{a.name} hears the decline")
    ctx.check("no match from a declined invite", not a.events_of("match_found", t) and not b.events_of("match_found", t))
    # an invite accepted: one click starts the casual match
    ctx.wait(lambda: (a.tab.friend_rows.get(fid) or {}).get("invite") == "ok" and a.tab.outgoing_invite is None, 15,
             f"{a.name} can invite again")
    t_decl = time.time()
    ctx.sleep(2.5)                  # (the lobby takes one invite per 2 s from a player: "one invite at a time")
    t = time.time()
    a.tab.tv_friends.selection_set(fid)
    a.tab.do_invite("casual")
    ctx.wait(lambda: a.saw_status(r"try again in \d+ s", t), 10,
             "a new invite right after the decline is held back (try again in ... s)")
    ctx.check("no second invite reached the friend yet", not any(e for e in b.events_of("invited", t)))
    ctx.sleep(max(0.0, 6.0 - (time.time() - t_decl)))
    t = time.time()
    a.tab.tv_friends.selection_set(fid)
    a.tab.do_invite("casual")
    ctx.wait(lambda: b.bar_button("Accept") is not None, 20, f"{b.name} gets the second invite")
    b.click("Accept")
    if not ctx.wait(lambda: latest(a, "match_start", t) and latest(b, "match_start", t), 40,
                    "the accepted invite starts the match on both PCs (no ready check)"):
        raise Abort("no match from the invite")
    mid = latest(a, "match_start", t)["match"]
    ctx.check("a casual match", not a.matches[mid].get("ranked"), a.matches[mid].get("ranked"))
    if not wait_fight(ctx, mid, (a, b), timeout=150):
        raise Abort("no fight")
    wait_results(ctx, mid, (a, b))
    row = match_row(ctx, mid, (a, b), "confirmed", "invited match")
    fps_check(ctx, row, (a, b))


@scenario("region_matchmaking", "12 1.1.2", suites=("lobby", "net"),
          desc="region first: two relay nodes (fake relays.json) behind simulated round trips; West1 is paired with "
               "West2 (est. ~50 ms) although Far (~220 ms) searched first; Far gets West1 only once the ping window "
               "has grown (80 ms + 20 ms/s)")
def region_matchmaking(ctx):
    rtt = {"main": (150, 150, 150), "usw": (20, 30, 200), "usc": (60, 70, 180)}
    _regional_world(ctx, real=False, rtt=rtt)
    w1 = ctx.player("E2E West1", kind="stub", env={"T5_STUB_SECONDS": 4})
    w2 = ctx.player("E2E West2", kind="stub", env={"T5_STUB_SECONDS": 4})
    far = ctx.player("E2E Far", kind="stub", env={"T5_STUB_SECONDS": 4})
    for i, p in enumerate((w1, w2, far)):
        _routed(ctx, p, i)
        login(ctx, p)
    ctx.wait(lambda: all(len(p.client.relay_rtts or {}) >= 2 for p in (w1, w2, far)), 20, "all three measured both relays")
    ctx.note(f"measured relay round trips: { {p.name: p.client.relay_rtts for p in (w1, w2, far)} }")
    t0 = time.time()
    far.press("quick")
    ctx.sleep(0.5)
    w1.press("quick")
    ctx.sleep(2.0)
    w2.press("quick")
    mid = found_both(ctx, w1, w2, t0, 20)
    ping = ((latest(w1, "match_found", t0) or {}).get("ping") or {}).get("ms")     # {"ms", "kind": "estimate", "known"}
    ctx.check("West1 is paired with West2 (near), not with Far who searched first", not latest(far, "match_found", t0),
              f"estimated ping {ping}")
    ctx.check("the near pair's estimate is the best relay path (~50 ms)", ping is not None and 30 <= float(ping) <= 100,
              ping)
    for p in (w1, w2):
        accept(ctx, p, mid)
    started_both(ctx, w1, w2, mid)
    wait_results(ctx, mid, (w1, w2), timeout=STUB_MATCH_SECONDS + 30)
    ctx.check("near match confirmed", [p.matches[mid].get("status") for p in (w1, w2)] == ["confirmed", "confirmed"])
    for p in (w1, w2):
        leave(ctx, p)
    ctx.wait(lambda: w1.action_on("quick"), 30, "West1 free again")
    ctx.check("Far is still searching (nobody near)", not latest(far, "match_found", t0))
    t1 = time.time()
    w1.press("quick")
    mid2 = found_both(ctx, w1, far, t1, 45)
    waited = (min(ts for ts, e in w1.events if e.get("t") == "match_found" and ts >= t1) - t1)
    ping2 = ((latest(w1, "match_found", t1) or {}).get("ping") or {}).get("ms")
    ctx.check("Far gets West1 once the window has grown to its ~220 ms (about 7 s, not at once, not never)",
              4.0 <= waited <= 20.0, f"after {waited:.1f} s, estimated ping {ping2}")
    ctx.check("the far pair's estimate is ~220 ms", ping2 is not None and 160 <= float(ping2) <= 300, ping2)
    for p in (w1, far):
        accept(ctx, p, mid2)
    started_both(ctx, w1, far, mid2)
    wait_results(ctx, mid2, (w1, far), timeout=STUB_MATCH_SECONDS + 30)
    ctx.check("far match confirmed", [p.matches[mid2].get("status") for p in (w1, far)] == ["confirmed", "confirmed"])


@scenario("old_client_111", "12 1.1.2", game=True, suites=("game",),
          desc="the real 1.1.1 Online tab, client and match driver (git tag v1.1.1) on the 1.1.2 lobby: two 1.1.1 "
               "launchers play a match and a rematch, then a 1.1.1 launcher plays a 1.1.2 one (same game build)")
def old_client_111(ctx):
    game_server(ctx)
    a = ctx.player("E2E Old111a", lobby="v1.1.1")
    b = ctx.player("E2E Old111b", lobby="v1.1.1")
    login(ctx, a)
    login(ctx, b)
    ctx.check("both run the 1.1.1 lobby code", all(type(p.client).__module__.startswith("t5lobby_v111") for p in (a, b)),
              [type(p.client).__module__ for p in (a, b)])
    _two_matches(ctx, a, b, "1.1.1 + 1.1.1")
    for p in (a, b):
        leave(ctx, p)
    ctx.wait(lambda: a.action_on("quick"), 30, "the 1.1.1 player is free again")
    c = ctx.player("E2E New112")
    login(ctx, c)
    if not _same_protocol(ctx, a):
        _never_paired(ctx, a, c, "1.1.1 + this release")
        return
    mid = queue_match(ctx, a, c, "quick")
    if not wait_fight(ctx, mid, (a, c), timeout=150):
        raise Abort("no fight")
    wait_results(ctx, mid, (a, c))
    row = match_row(ctx, mid, (a, c), "confirmed", "1.1.1 + 1.1.2")
    fps_check(ctx, row, (a, c))


def _stray_packets(seed):
    """Packets a stranger might send to a game's port before the match starts (netplay hardening, 1.1.2)."""
    import random
    import struct
    r = random.Random(seed)

    def hdr(kind, ver=3):
        return struct.pack("<IBBBBII", 0x504E3554, kind, ver, 2, 0, r.getrandbits(32), r.getrandbits(32))
    return [
        ("foreign-version HELLO, 6 bytes (ended the session before 1.1.2)", b"T5NP" + bytes([1, 2])),
        ("foreign-version HELLO, full header", hdr(1, ver=2) + bytes(12)),
        ("HELLO from a stranger", hdr(1) + bytes(12)),
        ("BYE from a stranger", hdr(3)),
        ("REJECT from a stranger", hdr(5)),
        ("PING from a stranger", hdr(4) + bytes(24)),
        ("garbage", bytes(r.getrandbits(8) for _ in range(64))),
        ("empty", b""),
        ("1400 bytes", b"T5NP" + bytes(1396)),
    ]


@scenario("net_stray_packets", "12 1.1.2", game=True, suites=("game", "net"),
          desc="netplay hardening: strangers' packets to both games' ports until FIGHT START (a 6-byte foreign HELLO, "
               "HELLO/BYE/REJECT/PING from a stranger, garbage), and copies of the opponent's packets played back from "
               "another address all match long: the match goes on, in sync")
def net_stray_packets(ctx):
    game_server(ctx)
    a = ctx.player("E2E Stray1")
    b = ctx.player("E2E Stray2")
    login(ctx, a)
    login(ctx, b)
    ctx.shaper.set(40, 0, 0)
    ctx.shaper.replay = 9
    stats0 = ctx.shaper.stats()
    pkts = _stray_packets(ctx.run.seed)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    sent = {"n": 0, "last": 0.0}
    try:
        mid = queue_match(ctx, a, b, "quick")
        ports = [getattr(getattr(p.tab.driver, "ticket", None), "local_port", None) for p in (a, b)]
        ctx.note(f"game ports {ports}; stray packets from {sock.getsockname()}: {[n for n, _d in pkts]}")

        def spray():
            now = time.time()
            if now - sent["last"] >= 0.25:
                sent["last"] = now
                for port in ports:
                    if port:
                        for _n, data in pkts:
                            try:
                                sock.sendto(data, ("127.0.0.1", int(port)))
                                sent["n"] += 1
                            except OSError:
                                pass
            return all(fight_started(p, mid) for p in (a, b))
        ok = ctx.wait(spray, 150, f"{mid}: FIGHT START on both PCs, strangers' packets arriving until then")
        ctx.note(f"{sent['n']} stray packets sent before FIGHT START")
        if not ok:
            raise Abort("no fight")
    finally:
        sock.close()
    wait_results(ctx, mid, (a, b))
    row = match_row(ctx, mid, (a, b), "confirmed", "stray packets before start, replayed packets")
    fps_check(ctx, row, (a, b))
    for p in (a, b):
        seg = p.log_segment(mid)
        ign = next((ln for ln in seg if "ignored (not the opponent's)" in ln), None)
        bad = next((ln for ln in seg if re.search(r"build_mismatch|peer lost|cannot connect|rejected", ln)), None)
        ctx.check(f"{p.name}'s game ignored the foreign HELLO (it arrived: the log says so)", ign is not None,
                  (ign or "no 'ignored (not the opponent's)' line").strip()[:200])
        ctx.check(f"{p.name}'s game: no build_mismatch / peer lost / reject", bad is None, (bad or "").strip()[:200])
    st = ctx.shaper.stats(stats0)
    dropped = sum(1 for p in (a, b) for ln in p.log_segment(mid) if "old packet of the opponent's" in ln)
    ctx.check("the games never answered the replayed copies' address (no session moved there)",
              st["replayed"] > 50 and st["to_replayer"] == 0, f"proxy {st}; 'old packet ... dropped' lines {dropped}")
    ctx.shaper.replay = 0


@scenario("net_unlocks_one_side", "12 1.1.2", game=True, suites=("game", "net"),
          desc="Settings -> Unlocks (Tekken 5 stages, free items) on one side only: online both games answer as a "
               "fresh save (patch 0044, gamedata-online), so the match and two rematches stay in sync")
def net_unlocks_one_side(ctx):
    if "unlock_stages" not in core.DEFAULTS:
        raise Skip("no unlock settings in this launcher (unlock-stages, 1.1.2)")
    game_server(ctx)
    a = ctx.player("E2E Unlocked")
    b = ctx.player("E2E Plain")
    a.app.settings.update(unlock_stages=True, unlock_items=True)
    for p in (a, b):
        p.app.settings.save()
    login(ctx, a)
    login(ctx, b)
    rows = _two_matches(ctx, a, b, "unlocks on one side", rematches=2)
    # (the launcher leaves T5_UNLOCK_* out of an online game's environment: core.UNLOCK_ENV; the game answers as a
    # fresh save online whatever it is given)
    la = _log_has_line(a, r"unlock: online game -- unlocks as on a fresh save")
    lb = _log_has_line(b, r"unlock: online game -- unlocks as on a fresh save")
    ctx.check("online, both games use the fresh save's unlocks (the unlock settings stay offline)",
              la is not None and lb is not None,
              f"{a.name}: {(la or '').strip()[:160]!r}; {b.name}: {(lb or '').strip()[:160]!r}")
    ctx.note(f"stages fought: {[(r.get('fight') or {}).get('stage') for r in rows]}")


@scenario("old_stages_match", "12 1.1.2", game=True, suites=("game", "net"),
          desc="a lobby with T5L_OLD_STAGES=1: the stage pool has the 15 Tekken 5 stages too; matches until one "
               "lands on a Tekken 5 stage by the lobby's own draw (forced if six do not), played in sync")
def old_stages_match(ctx):
    from t5lobby import fighters
    t5 = [s["key"] for s in fighters.table().stages if s.get("t5")]
    if not t5:
        raise Skip("no Tekken 5 stages in this tree (unlock-stages, 1.1.2)")
    game_server(ctx, T5L_OLD_STAGES=1)
    a = ctx.player("E2E OldSt1")
    b = ctx.player("E2E OldSt2")
    login(ctx, a)
    login(ctx, b)
    mid = queue_match(ctx, a, b, "quick")
    drawn, k = [], 0
    while True:
        if k:
            mid = rematch(ctx, a, b)
        stage = (a.matches[mid].get("fight") or {}).get("stage")
        drawn.append(stage)
        if not wait_fight(ctx, mid, (a, b), timeout=150):
            raise Abort("no fight")
        wait_results(ctx, mid, (a, b))
        row = match_row(ctx, mid, (a, b), "confirmed", f"old stages on, match {k + 1} ({stage})")
        fps_check(ctx, row, (a, b))
        if stage in t5:
            seg = a.log_segment(mid)
            ln = next((x for x in seg if "FIGHT START" in x and mid in x), "")
            ctx.check(f"a Tekken 5 stage drawn by the lobby ({stage}) and fought", bool(ln), ln.strip()[:200])
            break
        k += 1
        if k >= 6:
            ctx.note(f"six draws without a Tekken 5 stage ({drawn}): the next match is forced onto {t5[0]}")
            ctx.force_stage = t5[0]
            mid = rematch(ctx, a, b)
            if wait_fight(ctx, mid, (a, b), timeout=150):
                wait_results(ctx, mid, (a, b))
                match_row(ctx, mid, (a, b), "confirmed", f"old stages, forced {t5[0]}")
            ctx.force_stage = None
            break
    ctx.note(f"stages the lobby drew: {drawn}")


@scenario("net_start_mash", "12 1.1.2", game=True, suites=("game", "net"),
          desc="both players mash START during the fights (about every 4th input, also with an attack): online START "
               "never pauses -- taken out of both inputs on both PCs alike -- so a match and two rematches finish "
               "in sync")
def net_start_mash(ctx):
    import inspect
    import fight_flow_test
    if "start_every" not in inspect.signature(fight_flow_test.mash_script).parameters:
        raise Skip("no START mashing in this tree's mash scripts (online-no-pause, 1.1.2)")
    game_server(ctx)
    a = ctx.player("E2E Pause1", start_every=4, mash_gap=8)
    b = ctx.player("E2E Pause2", start_every=4, mash_gap=8)
    login(ctx, a)
    login(ctx, b)
    rows = _two_matches(ctx, a, b, "START mashed online", rematches=2)
    rx = re.compile(r"no pause online, the match: START taken out on (\d+) frame\(s\) of P1's input and (\d+) of P2's")
    for p in (a, b):
        cut = [tuple(int(x) for x in m.groups()) for ln in log_lines(p) for m in [rx.search(ln)] if m]
        ctx.check(f"{p.name}'s game took START out of both players' inputs in every match (no pause)",
                  len(cut) >= len(rows) and all(x > 0 and y > 0 for x, y in cut[:len(rows)]), cut)
    ctx.note(f"fight frames per match: {[(r[a.name]['result_file'] or {}).get('frames') for r in rows]}")


# ============================================================================== 12. spectating (docs/SPECTATE.md)
def _frame_times(p):
    """The last whole-run frame-time line of p's games (rb_net.cpp report), its recording cost lines and its live
    stream's end line."""
    from e2e_flows import _whole
    ft, cost, live = None, [], []
    rx = re.compile(r"frame times, whole run p50 ([\d.]+) p95 ([\d.]+) p99 ([\d.]+) ms; while fighting \((\d+) frames\) "
                    r"p50 ([\d.]+) p95 ([\d.]+) p99 ([\d.]+) ms")
    for ln in _whole(p):
        m = rx.search(ln)
        if m:
            ft = {"p50": float(m.group(1)), "p95": float(m.group(2)), "p99": float(m.group(3)),
                  "fight_frames": int(m.group(4)), "fight_p50": float(m.group(5)), "fight_p95": float(m.group(6)),
                  "fight_p99": float(m.group(7))}
        m = re.search(r"recording cost the frame ([\d.]+) us on average, ([\d.]+) us at most", ln)
        if m:
            cost.append((float(m.group(1)), float(m.group(2))))
        if "live stream" in ln and "ended" in ln:
            live.append(ln.split("] ", 1)[-1].strip())
    return ft, cost, live


def _verdict(p):
    from e2e_harness import read_json
    return read_json(os.path.join(p.out, "logs", "online", "watch-verdict.json"))


def _friend_watch(p, name):
    return any(f["name"] == name and f.get("watch") for f in (p.client.friend_list or {}).get("friends") or ())


def _spectate_case(ctx, watched, games=True):
    """A room match and a rematch in the running games (rollback), Ava (P1, the room's host) vs Bo. watched: Vi
    (Ava's friend) watches from the start through the Friends page, Wu (a guest) joins 60 s later through the
    Rooms list -- 4 games. Not watched: the same two players, the same mashing, no spectators and no live
    stream at all (launchers without the cap) -- the frame times to compare. games=False: watched, but the two
    spectators' launchers only receive the stream (no game on this PC): the players' PC does exactly what it
    does with spectators elsewhere, and the received files must be the players' file byte for byte.
    (At most 4 games at once.)"""
    if "spectate" not in features():
        raise Skip("this tree has no spectating")
    # (two rounds to win: the guest joins 60 s after the first spectator, and a one-round match -- in lockstep 54 s
    # from start to result once -- may be over by then, with nothing live to watch)
    game_server(ctx, T5L_ROUNDS=max(2, ctx.run.rounds))
    a = ctx.player("E2E Ava", char="steve", password="ava-pw-1")
    b = ctx.player("E2E Bo", char="hwoarang")
    v = w = None
    if watched:
        v = ctx.player("E2E Vi", password="vi-pw-1")
        w = ctx.player("E2E Wu")
        if not games:
            for p in (v, w):
                p.tab.spec._start_game = lambda path: None        # the stream only (their games would be on other PCs)
    else:
        for p in (a, b):
            p.tab.spec.client_kw = lambda: {"spectate": False}      # like an older launcher: no live stream at all
    login(ctx, a, "register")
    login(ctx, b)
    if watched:
        login(ctx, v, "register")
        login(ctx, w)
    a.set_char("steve")
    b.set_char("hwoarang")
    if watched:
        a.call(a.client.add_friend, "E2E Vi")
        ctx.wait(lambda: any(r["name"] == "E2E Ava" for r in (v.client.friend_list or {}).get("incoming") or ()), 15,
                 "Vi gets Ava's friend request")
        v.call(v.client.answer_friend, "E2E Ava", True)
        ctx.wait(lambda: any(f["name"] == "E2E Ava" for f in (v.client.friend_list or {}).get("friends") or ()), 15,
                 "Vi and Ava are friends")
    create_room(a)
    ctx.wait(lambda: (a.me or {}).get("status") == "room", 10, "Ava creates a room")
    ctx.wait(lambda: len(b.tab.tv_rooms.get_children()) == 1, 10, "the room is listed")
    rid = b.tab.tv_rooms.get_children()[0]
    t = time.time()
    b.tab.tv_rooms.selection_set(rid)
    b.press("join")
    mid = found_both(ctx, a, b, t)
    accept(ctx, a, mid)
    accept(ctx, b, mid)
    started_both(ctx, a, b, mid)
    sa = latest(a, "match_start", t) or {}
    if not watched:
        ctx.check("no stream id (no live stream)", "stream" not in sa, sa.get("stream"))
    else:
        ctx.check("the match has a stream id", sa.get("stream") == mid, sa.get("stream"))
        # Vi watches from the start: Friends -> Ava -> Watch
        ctx.wait(lambda: _friend_watch(v, "E2E Ava"), 30, "Vi's friends list: Ava can be watched")
        v.tab._fill_friends()
        v.tab.tv_friends.selection_set("f:E2E Ava")
        v.tab._set_friend_actions()
        ctx.require("Vi's Watch button is on", str(v.tab.friend_actions["watch"].cget("state")) == "normal")
        v.tab.friend_actions["watch"].invoke()
        t_v = time.time()
        ctx.wait(lambda: v.tab.spec.w is not None, 15, "Vi watches (the Spectating card)")
        if games:
            ctx.wait(lambda: (v.tab.spec.w or {}).get("game") is not None, 30, "Vi's game starts at once (it waits for the data)")
        ctx.wait(lambda: a.events_of("spectators", t_v), 15, "Ava is told somebody watches")
    wait_fight(ctx, mid, (a, b), timeout=180)
    if watched:
        if games:
            ctx.wait(lambda: (v.tab.spec.w or {}).get("state") == "playing", 120, "Vi's game plays the match")
        else:
            ctx.wait(lambda: (v.client.spec_watch or {}).get("ready"), 60, "Vi receives the session and its first match")
        # Wu joins late: Rooms -> Ava's room -> Watch
        ctx.sleep(max(0.0, 60.0 - (time.time() - t_v)))
        ctx.wait(lambda: any(r.get("watch") for r in w.client.rooms), 10, "the room's match can be watched")
        w.tab.tv_rooms.selection_set(rid)
        w.tab.spec.set_actions()
        ctx.require("Wu's Watch button is on", str(w.tab.actions["watch_room"].cget("state")) == "normal")
        w.tab.actions["watch_room"].invoke()
        ctx.note(f"Wu joins {time.time() - t_v:.0f} s after Vi")
        if games:
            ctx.wait(lambda: (w.tab.spec.w or {}).get("game") is not None, 30, "Wu's game starts (from the session's start)")
        else:
            ctx.wait(lambda: (w.client.spec_watch or {}).get("ready"), 60, "Wu receives the stream from the session's start")
    wait_results(ctx, mid, (a, b))
    mid2 = rematch(ctx, a, b)                  # (at once: the rematch window runs)
    ctx.check("the rematch continues the session", a.matches[mid2].get("cont"))
    rows = [match_row(ctx, mid, (a, b), "confirmed", "match 1")]
    wait_fight(ctx, mid2, (a, b), timeout=120)
    wait_results(ctx, mid2, (a, b))
    rows.append(match_row(ctx, mid2, (a, b), "confirmed", "rematch"))
    leave(ctx, a)                               # the set ends: the players' session (and its stream) ends
    if watched and not games:
        ctx.wait(lambda: all((p.tab.spec.w or {}).get("state") == "over" for p in (v, w)), 300,
                 "the stream ends for both spectators")
        with open(os.path.join(a.out, "logs", "online", "live", f"live-{mid}.t5live"), "rb") as f:
            src = f.read()
        for p, label in ((v, "Vi"), (w, "Wu")):
            with open(os.path.join(p.out, "logs", "online", "live", f"watch-{mid}.t5live"), "rb") as f:
                got = f.read()
            ctx.check(f"{label}'s file is the players' live stream byte for byte (and an END)",
                      got[:len(src)] == src and len(got) > len(src), f"{len(got)} / {len(src)} bytes")
        ctx.note(f"the live stream: {len(src)} bytes for the session")
    elif watched:
        ctx.wait(lambda: all((p.tab.spec.w or {}).get("state") == "over" for p in (v, w)), 900,
                 "both spectators' games end at the end of the stream")
        for p, label in ((v, "Vi (from the start)"), (w, "Wu (60 s late)")):
            vd = _verdict(p) or {}
            ms = vd.get("matches") or []
            ctx.check(f"{label}: identical to the live game", vd.get("identical") is True,
                      f"{vd.get('hashes_compared')} hashes compared, {vd.get('hash_mismatches')} different, "
                      f"{vd.get('uncompared')} uncompared, sync points {vd.get('sync_points')}/"
                      f"{vd.get('sync_points_recorded')}, setup problems {vd.get('setup_problems')}")
            ctx.check(f"{label}: both matches played, the same results", len(ms) == 2 and all(m.get("same") for m in ms),
                      [(m.get("winner"), m.get("hash"), m.get("same")) for m in ms])
            ctx.note(f"{label}: delay avg {vd.get('delay_avg')} s, max {vd.get('delay_max')} s; {vd.get('stalls')} waits "
                     f"({vd.get('stall_seconds')} s); {vd.get('received_bytes')} bytes for {vd.get('received_frames')} "
                     f"frames; end {vd.get('end')!r} / {vd.get('stream_end')!r}")
        fv, fw = _verdict(v) or {}, _verdict(w) or {}
        ctx.check("both spectators saw the same final hashes", bool(fv.get("matches")) and
                  [m.get("hash") for m in fv.get("matches") or []] == [m.get("hash") for m in fw.get("matches") or []],
                  [m.get("hash") for m in fv.get("matches") or []])
        ctx.check("Vi watched a few seconds behind", isinstance(fv.get("delay_avg"), (int, float)) and
                  0 < fv["delay_avg"] < 12, fv.get("delay_avg"))
    for p in (a, b):
        ft, cost, live = _frame_times(p)
        ctx.note(f"{p.name}: frame times {ft}; recording cost (avg us, max us) {cost[-3:]}; live {live[-1:]}")
    for r in rows:
        ctx.note(f"{r['label']}: " + ", ".join(f"{n}: fps {r[n]['result_file'].get('fps')}, desync "
                                                f"{r[n]['result_file'].get('desync')}" for n in r
                                                if isinstance(r[n], dict) and "result_file" in r[n]))


@scenario("spectate_training", "12 spectating", game=True, suites=("game",),
          desc="a training room (1.1.5: endless health, P1 at 70 % health, fights ended by a held SELECT, back to the "
               "select screen by themselves) watched from the start through Rooms: Watch; the spectator's game plays "
               "both fights with every recorded hash and result the same")
def spectate_training(ctx):
    if "spectate" not in features():
        raise Skip("this tree has no spectating")
    game_server(ctx)
    a = ctx.player("E2E Tia", char="steve")
    b = ctx.player("E2E Tom", char="hwoarang")
    v = ctx.player("E2E Val")
    for i, p in enumerate((a, b)):
        p.give_up_every, p.give_up_at = 2400, 2400 + 1200 * i
    for p in (a, b, v):
        login(ctx, p)
    if not a.client.training_ok():
        raise Skip("this game build or server has no training rooms")
    a.tab.life_var.set(a.tab.life_var.get().replace("100", "70"))
    a.tab.on_life()
    ctx.wait(lambda: a.client.life == 70, 10, "Tia's health handicap is set")
    t = time.time()
    a.press("room")
    w = a.tab.rooms_ui.window
    w.vars["training"].set(1)
    w.create_button.invoke()
    ctx.wait(lambda: (a.me or {}).get("status") == "room", 10, "Tia creates a training room")
    ctx.wait(lambda: len(b.tab.tv_rooms.get_children()) == 1, 10, "the room is listed")
    rid = b.tab.tv_rooms.get_children()[0]
    b.tab.tv_rooms.selection_set(rid)
    b.press("join")
    mid = found_both(ctx, a, b, t)
    accept(ctx, a, mid)
    accept(ctx, b, mid)
    started_both(ctx, a, b, mid)
    ctx.wait(lambda: any(r.get("watch") for r in v.client.rooms), 30, "the training room's match can be watched")
    v.tab.tv_rooms.selection_set(rid)
    v.tab.spec.set_actions()
    ctx.require("Val's Watch button is on", str(v.tab.actions["watch_room"].cget("state")) == "normal")
    v.tab.actions["watch_room"].invoke()
    ctx.wait(lambda: (v.tab.spec.w or {}).get("game") is not None, 30, "Val's game starts")
    mids = [mid]
    for k in range(2):
        if k:
            t0 = time.time() - 30
            ok = ctx.wait(lambda: any(e.get("match") not in mids for e in a.events_of("match_start", t0))
                          and any(e.get("match") not in mids for e in b.events_of("match_start", t0)), 60,
                          "the next training fight starts by itself")
            if not ok:
                raise Abort("no next training fight")
            mids.append([e for e in a.events_of("match_start", t0) if e.get("match") not in mids][-1]["match"])
        m = mids[-1]
        wait_fight(ctx, m, (a, b), timeout=180)
        wait_results(ctx, m, (a, b), timeout=400)
        match_row(ctx, m, (a, b), "training", f"training fight {k + 1}")
    for p in (b, a):            # Leave room (a training room: also during its next fight)
        ctx.wait(lambda: p.action_on("leave"), 30, f"{p.name}'s Leave room is on")
        p.press("leave")
        ctx.wait(lambda: (p.me or {}).get("status") == "idle", 20, f"{p.name} left the room")
    ctx.wait(lambda: (v.tab.spec.w or {}).get("state") == "over", 900, "Val's game ends at the end of the stream")
    vd = _verdict(v) or {}
    ms = vd.get("matches") or []
    ctx.check("Val: identical to the live games", vd.get("identical") is True,
              f"{vd.get('hashes_compared')} hashes compared, {vd.get('hash_mismatches')} different, "
              f"{vd.get('uncompared')} uncompared, setup problems {vd.get('setup_problems')}")
    ctx.check("Val: both training fights played, the same results", len(ms) >= 2 and all(m.get("same") for m in ms),
              [(m.get("winner"), m.get("hash"), m.get("same")) for m in ms])


@scenario("spectate_live", "12 spectating", game=True, suites=("game",),
          desc="a room match and a rematch in the running games (rollback); a friend watches from the start "
               "(Friends: Watch), a guest joins 60 s late (Rooms: Watch); both spectators' games play the "
               "session with every recorded hash and result the same, a few seconds behind")
def spectate_live(ctx):
    _spectate_case(ctx, True)


@scenario("spectate_baseline", "12 spectating", game=True, suites=("game",),
          desc="the same two players and the same match without spectators or live stream: the frame times to "
               "compare with spectate_live")
def spectate_baseline(ctx):
    _spectate_case(ctx, False)


@scenario("spectate_stream", "12 spectating", game=True, suites=("game",),
          desc="watched by two spectators whose launchers only receive (no spectator games on this PC): the "
               "players' frame times with spectators, to compare with spectate_baseline; the received files are "
               "the players' stream byte for byte")
def spectate_stream(ctx):
    _spectate_case(ctx, True, games=False)


# ---------------------------------------------------------------------------- 1.2.0: watch your room's table
def _keep_verdicts(p):
    """Each spectator game's verdict file, kept before the next spectator game of p removes it (tk_spectate.py starts
    every game with a fresh watch-verdict.json)."""
    from e2e_harness import read_json
    kept = []
    spec = p.tab.spec
    start = spec._start_game

    def start_game(path):
        v = read_json(os.path.join(p.out, "logs", "online", "watch-verdict.json"))
        if v is not None:
            kept.append(v)
        return start(path)
    spec._start_game = start_game
    p.verdicts = kept
    return kept


def _auto_w(p):
    w = p.tab.spec.w
    return w if w is not None and w.get("automatic") == "table" else None


AUTOWATCH_TIMES = {}      # the scenarios' measurements, also written to <run>/autowatch_times.json


def _room_autowatch(ctx, real, auto=True):
    """A community room for 4 (one match at a time, winner stays). Ana and Ben play; Cy and Dee wait and -- with
    "Automatically watch" (on by default) -- watch the table's match in their own spectator games without pressing
    anything. The next pair's countdown closes the spectator game of whoever it names, and that match must start as
    fast as without auto-watch (auto=False: the same room with the box unticked, the times to compare). The other
    waiting member keeps watching: the next pair's match is picked up by itself. A waiting member whose own game
    stays open (a persistent game kept for the next match) is not made to close it; the room row says why."""
    if "spectate" not in features():
        raise Skip("this tree has no spectating")
    if real:
        game_server(ctx, T5L_ROOM_NEXT_SECONDS=4)
    else:
        stub_server(ctx, T5L_ROOM_NEXT_SECONDS=2)
    kind = "real" if real else "stub"
    chars = ("jin", "paul", "steve", "law")
    ps = [ctx.player(n, kind=kind, char=ch) for n, ch in zip(("E2E Ana", "E2E Ben", "E2E Cy", "E2E Dee"), chars)]
    a, b, c, d = ps
    for p, ch in zip(ps, chars):
        p.app.settings["auto_watch_table"] = auto
        login(ctx, p)
        p.set_char(ch)
    for p in (c, d):
        _keep_verdicts(p)
    _create_room_window(a, size=4)
    ctx.wait(lambda: (a.client.my_room or {}).get("size") == 4, 10, "Ana's room for 4")
    rid = a.client.my_room["id"]
    t1 = time.time() - 0.5                               # match 1 starts as soon as Ben sits down
    for p in (b, c, d):                                  # in this order: the line is Ana, Ben, Cy, Dee
        ctx.wait(lambda p=p: p.tab.tv_rooms.exists(rid), 10, f"{p.name}: the room is listed")
        p.tab.tv_rooms.selection_set(rid)
        p.press("join")
        ctx.wait(lambda p=p: (p.client.my_room or {}).get("id") == rid, 10, f"{p.name} joins")
    ctx.wait(lambda: all(p.action_on("room_autowatch") for p in ps), 10, "the room row offers 'Automatically watch'")
    ctx.check("... ticked as set", all(bool(p.tab.rooms_ui.autowatch_var.get()) == auto for p in ps))
    mid1 = found_both(ctx, a, b, t1, timeout=30)
    ctx.check("match 1: Ana vs Ben (the first two of the line)", not latest(c, "match_found", t1) and
              not latest(d, "match_found", t1))
    accept(ctx, a, mid1)
    accept(ctx, b, mid1)
    started_both(ctx, a, b, mid1, timeout=60)
    if auto:
        for p in (c, d):
            ctx.wait(lambda p=p: _auto_w(p) is not None, 30, f"{p.name} watches the table by itself")
            ctx.check(f"{p.name}: it is Ana vs Ben's match", (_auto_w(p) or {}).get("match") == mid1,
                      (_auto_w(p) or {}).get("match"))
            if real:
                ctx.wait(lambda p=p: (_auto_w(p) or {}).get("game") is not None, 60,
                         f"{p.name}'s spectator game starts")
    else:
        ctx.sleep(5.0)
        ctx.check("unticked: nobody watches", c.tab.spec.w is None and d.tab.spec.w is None)
    if real:
        wait_fight(ctx, mid1, (a, b), timeout=180)
        if auto:
            for p in (c, d):
                ctx.wait(lambda p=p: (_auto_w(p) or {}).get("state") == "playing", 120, f"{p.name}'s game plays it")
    wait_results(ctx, mid1, (a, b), timeout=400 if real else 90)
    rows = [match_row(ctx, mid1, (a, b), "confirmed", "match 1")] if real else []
    # the countdown names the next pair: when does each of them have no spectator game any more
    t_next = {}

    def next_pair():
        r = c.client.my_room or {}
        pair = (r.get("next") or {}).get("players") or []
        if len(pair) == 2 and "pair" not in t_next:
            t_next["pair"], t_next["at"] = list(pair), time.time()
        if "pair" in t_next:
            for p in ps:
                if p.me["id"] in t_next["pair"] and p.name not in t_next and _auto_w(p) is None and not (
                        p in (c, d) and p.game_running()):
                    t_next[p.name] = time.time()
        return "pair" in t_next and all(p.name in t_next for p in ps if p.me["id"] in t_next["pair"])
    ctx.wait(next_pair, 60, "the countdown names the next pair; their spectator games are closed")
    by_id = {p.me["id"]: p for p in ps}
    pair2 = [by_id[i] for i in t_next["pair"]]
    ctx.note(f"match 2: {pair2[0].name} vs {pair2[1].name}")
    mid2 = found_both(ctx, pair2[0], pair2[1], t_next["at"] - 0.5, timeout=30)
    for p in pair2:
        ctx.check(f"{p.name}: its spectator game was closed before its ready check",
                  p.name in t_next and t_next[p.name] <= (p.matches.get(mid2) or {}).get("found", 0) + 0.2,
                  f"closed {t_next.get(p.name, 0) - t_next['at']:+.2f} s after the countdown started")
    accept(ctx, pair2[0], mid2)
    accept(ctx, pair2[1], mid2)
    started_both(ctx, pair2[0], pair2[1], mid2, timeout=60)
    waiting2 = [p for p in ps if p not in pair2]
    fresh = [p for p in waiting2 if p in (c, d)]
    kept = [p for p in waiting2 if p not in (c, d)]
    if auto:
        for p in fresh:
            ctx.wait(lambda p=p: (_auto_w(p) or {}).get("match") == mid2, 60,
                     f"{p.name} watches the next pair's match by itself")
        for p in kept:
            ctx.wait(lambda p=p: bool(p.tab.rooms_ui.autowatch_text.get()), 15,
                     f"{p.name}: its own game stays open -- the room row says why it does not watch")
            ctx.check(f"{p.name}: its own game was not closed for watching", p.tab.spec.w is None and p.game_running())
    if real:
        wait_fight(ctx, mid2, pair2, timeout=180)
    wait_results(ctx, mid2, pair2, timeout=400 if real else 90)
    if real:
        rows.append(match_row(ctx, mid2, pair2, "confirmed", "match 2"))
    times = {}
    for label, mid, pair in (("match 1", mid1, (a, b)), ("match 2", mid2, pair2)):
        for p in pair:
            m = p.matches.get(mid) or {}
            if m.get("found") and m.get("started"):
                times[f"{label}|{p.name}"] = [round(m["started"] - m["found"], 2),
                                              round(m["fight_at"] - m["found"], 2) if m.get("fight_at") else None]
    for key, (start, fight) in times.items():
        ctx.note(f"{key}: ready check -> match start {start:.1f} s" +
                 (f", -> FIGHT START {fight:.1f} s" if fight is not None else ""))
    closed = {n: round(t - t_next["at"], 2) for n, t in t_next.items() if n not in ("pair", "at")}
    ctx.note(f"spectator game gone after the countdown started (s): {closed}")
    AUTOWATCH_TIMES[f"{'on' if auto else 'off'}_{kind}_{int(time.time())}"] = {"times": times, "closed": closed}
    try:
        with open(os.path.join(ctx.run.out, "autowatch_times.json"), "w", encoding="utf-8") as f:
            json.dump(AUTOWATCH_TIMES, f, indent=1)
    except OSError:
        pass
    if auto and real:
        from e2e_harness import read_json
        for p in fresh:
            ctx.wait(lambda p=p: _auto_w(p) is None or (_auto_w(p) or {}).get("state") == "over", 600,
                     f"{p.name}'s spectator game ends with match 2's stream")
        for p in (c, d):
            last = read_json(os.path.join(p.out, "logs", "online", "watch-verdict.json"))
            verdicts = list(p.verdicts) + ([last] if last is not None and last not in p.verdicts else [])
            for k, vd in enumerate(verdicts):
                ms = vd.get("matches") or []
                ctx.note(f"{p.name} watch {k + 1}: identical {vd.get('identical')}, {vd.get('hashes_compared')} "
                         f"hashes, {vd.get('hash_mismatches')} different, results "
                         f"{[(m.get('winner'), m.get('hash'), m.get('same')) for m in ms]}, end {vd.get('end')!r}")
            done = [vd for vd in verdicts if vd.get("matches")]
            # (a spectator game closed for its own turn wrote no verdict: only what it saw to the end counts)
            ctx.check(f"{p.name}: what it watched is identical to the live game (no hash differs)",
                      (bool(done) or p not in fresh) and all(not vd.get("hash_mismatches") and
                                                             vd.get("identical") is not False for vd in done),
                      f"{len(done)} verdict(s)")
            if not done:
                # its only watch was closed by its own turn: the status file of that spectator game has what it
                # compared until then
                st = read_json(os.path.join(p.out, "logs", "online", "watch-status.json")) or {}
                ctx.check(f"{p.name}: its watch, closed by its own turn, was identical until then",
                          (st.get("hashes_compared") or 0) > 0 and st.get("hash_mismatches") == 0,
                          f"{st.get('hashes_compared')} hashes, {st.get('hash_mismatches')} different")
        for p in fresh:
            last = read_json(os.path.join(p.out, "logs", "online", "watch-verdict.json")) or {}
            nxt = ((p.client.my_room or {}).get("next") or {}).get("players") or []
            if p.me["id"] in nxt and not last.get("matches"):
                # Winner stays: after match 2 this watcher is next in the line, so its own turn closed the spectator
                # game before the KO (as it must) and no verdict was written. What it had compared up to then is in
                # the status file the game keeps while it plays.
                st = read_json(os.path.join(p.out, "logs", "online", "watch-status.json")) or {}
                ctx.check(f"{p.name}: the next pair's match watched until its own turn came, identical so far",
                          (st.get("hashes_compared") or 0) > 0 and st.get("hash_mismatches") == 0,
                          f"{st.get('hashes_compared')} hashes, {st.get('hash_mismatches')} different, frame "
                          f"{st.get('frame')} of {st.get('received')} received")
                ctx.check(f"{p.name}: its own turn closed the spectator game", _auto_w(p) is None)
            else:
                ctx.check(f"{p.name}: the next pair's match watched to its end, identical",
                          last.get("identical") is True and len(last.get("matches") or []) >= 1,
                          f"{last.get('hashes_compared')} hashes")
    for r in rows:
        ctx.note(f"{r['label']}: " + ", ".join(f"{n}: fps {r[n]['result_file'].get('fps')}, desync "
                                                f"{r[n]['result_file'].get('desync')}" for n in r
                                                if isinstance(r[n], dict) and "result_file" in r[n]))
    for p in ps:
        if p.action_on("leave"):
            p.press("leave")


@scenario("room_autowatch_stub", "12 spectating", suites=("quick", "lobby"),
          desc="a room for 4 (stub games): the two waiting members watch the table by themselves, the watch of the "
               "one the countdown names ends at once, the other picks up the next pair's match")
def room_autowatch_stub(ctx):
    _room_autowatch(ctx, False)


@scenario("room_autowatch", "12 spectating", game=True, suites=("game",),
          desc="a room for 4 with real games: two play, two watch the table in their own spectator games by "
               "themselves (identical hashes); the next player's spectator game closes at the countdown and its "
               "match starts as fast as without; the other waiting member watches the next pair's match too")
def room_autowatch(ctx):
    _room_autowatch(ctx, True)


@scenario("room_autowatch_off", "12 spectating", game=True, suites=("game",),
          desc="room_autowatch with 'Automatically watch' unticked: nobody watches; the ready check -> FIGHT START "
               "times to compare")
def room_autowatch_off(ctx):
    _room_autowatch(ctx, True, auto=False)


# ============================================================================== 13. 1.1.3 together
# Tournaments + custom costumes + spectating + the relay fallback in one run (the 1.1.3 integration): a tournament
# set with both players in their custom costumes and a spectator watching it from the bracket, in rollback and in
# lockstep; a match whose one game hears nothing (T5_NET_TEST_INBOUND=block) moving onto the relay, with costumes
# and a spectator who was already watching.
RE_COSTUMES = re.compile(r"\[df\] frame \d+: costumes written: (.*); blocks hash ([0-9A-F]{16})")


def _costume_saves():
    """Two offline saves with custom costumes (the system save's SYS-DATA; game data -- never in the repository):
    E2E_COSTUME_A (Kazuya and Lili customized) and E2E_COSTUME_B (Heihachi and Lili)."""
    a, b = os.environ.get("E2E_COSTUME_A"), os.environ.get("E2E_COSTUME_B")
    if not (a and b and os.path.isfile(a) and os.path.isfile(b)):
        raise Skip("no costume saves: E2E_COSTUME_A / E2E_COSTUME_B name two SYS-DATA files with customizations")
    return a, b


def _costume_lines(p):
    """Every "costumes written" line of p's games, in order: [(what each side got, blocks hash)]."""
    from e2e_flows import _whole
    out = []
    for ln in _whole(p):
        m = RE_COSTUMES.search(ln)
        if m:
            out.append((re.sub(r" \(fighter 0x[0-9A-F]+\)", "", m.group(1)), m.group(2)))
    return out


def _costume_checks(ctx, label, a, b, spectators=(), n_matches=None):
    """Both players' games wrote the same costume blocks at every FIGHT START, both sides custom; every spectator's
    game wrote the very same blocks (from the stream) for every match it played."""
    la, lb = _costume_lines(a), _costume_lines(b)
    ctx.check(f"{label}: both PCs wrote the same costume blocks at every FIGHT START", bool(la) and la == lb,
              f"{a.name}: {la} / {b.name}: {lb}")
    if n_matches is not None:
        ctx.check(f"{label}: costumes written for each of the {n_matches} match(es)", len(la) == n_matches, len(la))
    ctx.check(f"{label}: both fighters in their own custom costumes", bool(la) and
              all(t.count(": custom") == 2 for t, _h in la), [t for t, _h in la])
    for v in spectators:
        lv = _costume_lines(v)
        ctx.check(f"{label}: {v.name}'s game wrote the players' costume blocks for every match (from the stream)",
                  bool(lv) and [h for _t, h in lv] == [h for _t, h in la], f"{[h for _t, h in lv]} / "
                                                                            f"{[h for _t, h in la]}")
        ctx.check(f"{label}: {v.name} sees both custom costumes", bool(lv) and
                  all(t.count("custom (replay)") == 2 for t, _h in lv), [t for t, _h in lv])
    ctx.note(f"{label}: costumes {la}")
    return la


def _spectator_verdict(ctx, label, v, n_matches=None):
    vd = _verdict(v) or {}
    ms = vd.get("matches") or []
    ctx.check(f"{label}: {v.name}'s game identical to the live games", vd.get("identical") is True,
              f"{vd.get('hashes_compared')} hashes compared, {vd.get('hash_mismatches')} different, "
              f"{vd.get('uncompared')} uncompared, sync points {vd.get('sync_points')}/{vd.get('sync_points_recorded')}, "
              f"setup problems {vd.get('setup_problems')}")
    ctx.check(f"{label}: {v.name}: every match played, the same results", bool(ms) and all(m.get("same") for m in ms)
              and (n_matches is None or len(ms) == n_matches), [(m.get("winner"), m.get("hash"), m.get("same"))
                                                                for m in ms])
    ctx.check(f"{label}: {v.name}: no setup problem (fighters, stage, costume blocks)", vd.get("setup_problems") == 0,
              vd.get("setup_problems"))
    ctx.note(f"{label}: {v.name}: {vd.get('hashes_compared')} hashes, delay avg {vd.get('delay_avg')} s, max "
             f"{vd.get('delay_max')} s, {vd.get('received_frames')} frames, end {vd.get('end')!r} / "
             f"{vd.get('stream_end')!r}")
    return vd


def _tour_watch_case(ctx, lockstep=False, slow=None):
    """A two-player single-elimination tournament (best of 3): Ava (Kazuya, her customized save) vs Bo (Lili, his),
    both in their custom costumes; Vi watches the set from the Tournaments page (bracket -> the set -> Watch) and
    her game shows the whole set with both costumes, identical to the players' games. lockstep: T5_RB_MODE=off on
    every game (3 games at once). slow: Bo's game made slower ({PS3_TEST_SLOW_GAME_US, PS3_TEST_SLOW_XLAT_US}, patch
    0059's test hooks, docs/WEAK_PC.md): its late frames are shown when ready -- the spectator must stay identical."""
    if not {"tournaments", "spectate"} <= features():
        raise Skip("this tree has no tournaments or no spectating")
    sa, sb = _costume_saves()
    game_server(ctx, T5L_TOUR_NOSHOW=300, T5L_TOUR_TICK=0.2)
    env = {"T5_RB_MODE": "off"} if lockstep else {}
    a = ctx.player("E2E Ava", char="kazuya", password="ava-pw-1", env=dict(env, T5_COSTUME_SAVE=sa))
    b = ctx.player("E2E Bo", char="lili", password="bo-pw-1", env=dict(env, T5_COSTUME_SAVE=sb, **(slow or {})))
    v = ctx.player("E2E Vi", password="vi-pw-1", env=env)
    for p in (a, b, v):
        login(ctx, p, "register")
    a.set_char("kazuya")
    b.set_char("lili")
    t = a.client.tour_create("E2E Cup", fmt="single", set_wins=2, start=time.time() + 600, max_players=8)
    tid = t["id"]
    for p in (a, b):
        p.client.tour_join(tid)
    since = time.time()
    a.client.tour_admin(tid, "start")
    for p in (a, b):
        ctx.wait(lambda p=p: p.bar_button("Accept") is not None, 30, f"{p.name}: the set is called (Accept)")
        p.click("Accept")
    if not ctx.wait(lambda: latest(a, "match_start", since) and latest(b, "match_start", since), 90,
                    "the set's first game starts on both PCs"):
        raise Abort("the tournament set did not start")
    ev = latest(a, "match_start", since)
    mid = ev["match"]
    tset = (ev.get("set") or {}).get("tournament") or {}
    ctx.check("game 1 is the tournament set's", tset.get("id") == tid, tset)
    sid = tset.get("set")
    # Vi: Online tab -> Tournaments -> E2E Cup -> the set in the bracket -> Watch
    tab = v.tab
    tab.nb.select(tab.tours_page)
    tab._on_subtab()
    tab.tours.select(tid)
    ctx.wait(lambda: sid in getattr(tab.tours.bracket, "boxes", {}), 30, "Vi sees the bracket")
    tab.tours.select_set(sid)
    if not ctx.wait(lambda: str(tab.tours.page["watch"].cget("state")) == "normal", 60,
                    "Vi's Watch button for the set is on (its game is being played, both allow spectators)"):
        raise Abort("the set cannot be watched")
    tab.tours.page["watch"].invoke()
    t_v = time.time()
    ctx.wait(lambda: (tab.spec.w or {}).get("game") is not None, 30, "Vi's game starts at once (it waits for the data)")
    ctx.check("the Spectating card says TOURNAMENT", (tab.spec.w or {}).get("tournament", {}).get("set") == sid,
              (tab.spec.w or {}).get("tournament"))
    ctx.wait(lambda: a.events_of("spectators", t_v), 20, "Ava is told somebody watches")
    rows, mids = [], [mid]
    for k in range(3):
        if not wait_fight(ctx, mid, (a, b), timeout=180):
            raise Abort(f"game {k + 1}: no fight")
        wait_results(ctx, mid, (a, b))
        rows.append(match_row(ctx, mid, (a, b), "confirmed", f"game {k + 1}"))
        t_res = max(p.matches[mid].get("result") or 0 for p in (a, b))
        ended = ctx.wait(lambda: a.events_of("set_end", since) or (latest(a, "match_start", t_res - 0.5) and
                                                                   latest(b, "match_start", t_res - 0.5)), 60,
                         f"game {k + 1}: the set ends or its next game starts", fail=False)
        if not ended:
            raise Abort("neither the end of the set nor its next game")
        if a.events_of("set_end", since):
            break
        nxt = latest(a, "match_start", t_res - 0.5)["match"]
        ctx.check(f"game {k + 2}: continues in the running games (the same session, the same stream)",
                  a.matches[nxt].get("cont"), a.matches[nxt].get("cont"))
        mid = nxt
        mids.append(mid)
    ctx.wait(lambda: a.events_of("set_end", since) and b.events_of("set_end", since), 30, "the set ends on both PCs")
    se = latest(a, "set_end", since) or {}
    ctx.note(f"set: {se.get('wins')} in {se.get('games')} game(s), {se.get('status')}")
    full = {}
    ok = ctx.wait(lambda: (full.update(a.client.tour_get(tid)) or True) and full.get("state") == "finished", 60,
                  "the tournament is finished", fail=False)
    row = next((s for s in (full.get("bracket") or {}).get("sets") or () if s["id"] == sid), {})
    ctx.check("the bracket has the set's result from its games", ok and row.get("state") == "done" and
              row.get("reason") is None and full.get("champion") in ("E2E Ava", "E2E Bo"),
              f"{row.get('state')} {row.get('score')} {row.get('reason')}, champion {full.get('champion')}")
    ctx.wait(lambda: (tab.spec.w or {}).get("state") == "over", 600, "Vi's game ends at the end of the stream")
    _spectator_verdict(ctx, "tournament set", v, n_matches=len(mids))
    _costume_checks(ctx, "tournament set", a, b, (v,), n_matches=len(mids))
    if slow:
        from e2e_flows import _whole
        lines = _whole(b)
        late = [int(m.group(1)) for m in (re.search(r"\[slow-frames\].* (\d+) late for their vblank", ln) for ln in lines)
                if m]
        ctx.check("Bo's slowed game showed frames late for their vblank when ready (patch 0059)",
                  any(n > 0 for n in late) and any("PS3_TEST_SLOW_GAME_US" in ln for ln in lines), late)
        fps = [r[n]["result_file"].get("fps") for r in rows for n in r if n == "E2E Bo" and isinstance(r[n], dict)
               and "result_file" in r[n]]
        ctx.note(f"Bo's game slowed by {slow}: late frames per [slow-frames] window {late}; fps per game {fps}")
    for r in rows:
        ctx.note(f"{r['label']}: " + ", ".join(f"{n}: fps {r[n]['result_file'].get('fps')}, desync "
                                                f"{r[n]['result_file'].get('desync')}, hash "
                                                f"{r[n]['result_file'].get('hash')}" for n in r
                                                if isinstance(r[n], dict) and "result_file" in r[n]))
        ctx.matches.append(r)


@scenario("int_tour_watch", "13 integration 1.1.3", game=True, suites=("game",),
          desc="a tournament set (best of 3, rollback) with both players in their custom costumes, watched from the "
               "bracket (Tournaments: Watch): every game confirmed in sync, the spectator's game identical and showing "
               "both costumes")
def int_tour_watch(ctx):
    _tour_watch_case(ctx)


@scenario("int_tour_watch_ls", "13 integration 1.1.3", game=True, suites=("game",),
          desc="int_tour_watch in lockstep (T5_RB_MODE=off on every game)")
def int_tour_watch_ls(ctx):
    _tour_watch_case(ctx, lockstep=True)


@scenario("int_tour_watch_slow", "13 integration 1.1.3", game=True, suites=("game",),
          desc="int_tour_watch (rollback) with one player's game slowed (PS3_TEST_SLOW_GAME_US=10000, "
               "PS3_TEST_SLOW_XLAT_US=2000): its late frames are shown when ready (patch 0059); every game in sync, the "
               "spectator identical with both costumes")
def int_tour_watch_slow(ctx):
    _tour_watch_case(ctx, slow={"PS3_TEST_SLOW_GAME_US": "10000", "PS3_TEST_SLOW_XLAT_US": "2000"})


@scenario("int_fw_costumes", "13 integration 1.1.3", game=True, suites=("game", "net"),
          desc="one game blocked completely (T5_NET_TEST_INBOUND=block), the lobby found the direct path: after 15 s of "
               "silence the match moves onto the relay; both costume tables go through the relay, a spectator who "
               "watched from the start gets the session started again on the same stream")
def int_fw_costumes(ctx):
    from t5lobby import nat as _nat
    if not hasattr(_nat, "InboundFilter") or "spectate" not in features():
        raise Skip("this tree has no firewall fallback or no spectating")
    sa, sb = _costume_saves()
    game_server(ctx)
    a = ctx.player("E2E FwAva", char="kazuya", password="fwava-pw-1", env={"T5_COSTUME_SAVE": sa})
    b = ctx.player("E2E FwBo", char="lili", env={"T5_COSTUME_SAVE": sb})
    v = ctx.player("E2E FwVi", password="fwvi-pw-1")
    login(ctx, a, "register")
    login(ctx, b)
    login(ctx, v, "register")
    a.set_char("kazuya")
    b.set_char("lili")
    a.call(a.client.add_friend, "E2E FwVi")
    ctx.wait(lambda: any(r["name"] == "E2E FwAva" for r in (v.client.friend_list or {}).get("incoming") or ()), 15,
             "Vi gets Ava's friend request")
    v.call(v.client.answer_friend, "E2E FwAva", True)
    ctx.wait(lambda: any(f["name"] == "E2E FwAva" for f in (v.client.friend_list or {}).get("friends") or ()), 15,
             "Vi and Ava are friends")
    ctx.shaper.set(0, 0, 0, on=True, ip="127.0.0.2")       # the "internet" between the games: not 127.0.0.1
    a.set_firewall("block", None)                          # Ava's game hears nothing but 127.0.0.1
    since = time.time()
    mid = queue_match(ctx, a, b, "quick")
    first = latest(a, "match_start", since) or {}
    ctx.check("the lobby found the direct path first", first.get("path") in ("direct", "lan"), first.get("path"))
    # Vi watches at once: Friends -> Ava -> Watch (before the fallback)
    ctx.wait(lambda: _friend_watch(v, "E2E FwAva"), 30, "Vi's friends list: Ava can be watched")
    v.tab._fill_friends()
    v.tab.tv_friends.selection_set("f:E2E FwAva")
    v.tab._set_friend_actions()
    if str(v.tab.friend_actions["watch"].cget("state")) == "normal":
        v.tab.friend_actions["watch"].invoke()
        ctx.wait(lambda: (v.tab.spec.w or {}).get("game") is not None, 30, "Vi's game starts (it waits for the data)")
        t_watch = time.time()
    else:
        t_watch = None
        ctx.check("Vi could watch before the fallback", False, "the Watch button stayed off")
    ok = ctx.wait(lambda: len(a.events_of("match_start", since)) >= 2 and len(b.events_of("match_start", since)) >= 2,
                  120, "the match moves onto the relay (a second match_start on both PCs)")
    if not ok:
        for p in (a, b):
            ctx.note(f"{p.name}: statuses {[x for ts, x in p.statuses if ts >= since][-8:]}")
        raise Abort("no relay fallback")
    second = a.events_of("match_start", since)[-1]
    ctx.check("relay after the fallback, the same match and stream", second.get("path") == "relay" and
              second.get("match") == mid and second.get("stream") == first.get("stream"),
              f"{second.get('path')} {second.get('match')} {second.get('stream')}")
    ctx.check("Ava's launcher shows the firewall hint", bool(a.tab.fw_hint_var.get()), repr(a.tab.fw_hint_var.get()))
    if not wait_fight(ctx, mid, (a, b), timeout=240):
        raise Abort("no fight after the fallback")
    wait_results(ctx, mid, (a, b))
    row = match_row(ctx, mid, (a, b), "confirmed", "fallback match")
    ctx.matches.append(row)
    ctx.check("Ava's game ran with the emulated firewall (block)", _fw_count(a, RE_FW_EMULATED) >= 1,
              _fw_count(a, RE_FW_EMULATED))
    for p in (a, b):
        ctx.check(f"{p.name} never saw \"could not be reached\"", not p.saw_status(r"could not be reached", since),
                  [x for ts, x in p.statuses if ts >= since][-3:])
    # the costume tables went through the relay: the same blocks on both PCs, both custom
    _costume_checks(ctx, "fallback match", a, b, (v,) if t_watch else (), n_matches=1)
    for p in (a, b):
        lines = [ln for ln in log_lines(p) if "costume table" in ln or "live stream" in ln]
        ctx.note(f"{p.name}: {lines[-8:]}")
    leave(ctx, a)
    leave(ctx, b)
    if t_watch:
        ctx.wait(lambda: (v.tab.spec.w or {}).get("state") == "over", 600, "Vi's game ends at the end of the stream")
        _spectator_verdict(ctx, "fallback match", v, n_matches=1)
    a.set_firewall(None, None)
    ctx.shaper.set(0, 0, 0, on=False)


# ============================================================================== 14. private and community rooms (1.1.3)
# docs/ONLINE.md "Rooms": a room locked with a password or an invite code, made in the launcher's Create room window;
# a community room whose members take turns.
PRIVATE_PW = "E2E Kuma Night 5"


def _need_private_rooms():
    if "private_rooms" not in features():
        raise Skip("this tree has no private rooms")


def _create_room_window(p, size=2, access="Anybody", password="", hidden=False, rotation="Winner stays"):
    """The launcher's Create room window (tk_rooms.py), filled in like a player would, then Create."""
    from t5lobby.i18n import t
    p.press("room")
    w = p.tab.rooms_ui.window
    if w is None:
        raise Abort(f"{p.name}: Create room opened no window (a server without private rooms?)")
    w.vars["size"].set(str(size))
    w.vars["rotation"].set(t(rotation))
    w.vars["access"].set(t(access))
    w.vars["password"].set(password)
    w.vars["hidden"].set(1 if hidden else 0)
    w.create_button.invoke()


@scenario("private_room", "14 private rooms", game=True, suites=("game",),
          desc="a room locked with a password (the Create room window): listed as locked, a wrong password refused, "
               "the right one lets the second player in; one real match in it (rollback) confirmed and in sync; the "
               "password nowhere in the server's log")
def private_room(ctx):
    _need_private_rooms()
    srv = game_server(ctx)
    a = ctx.player("E2E Pia", char="jin")
    b = ctx.player("E2E Rex", char="paul")
    login(ctx, a)
    login(ctx, b)
    a.set_char("jin")
    b.set_char("paul")
    _create_room_window(a, access="Private (password)", password=PRIVATE_PW)
    ctx.wait(lambda: (a.client.my_room or {}).get("lock") == "password", 10, "the private room is made")
    rid = a.client.my_room["id"]
    ctx.wait(lambda: b.tab.tv_rooms.exists(rid), 10, "the room is listed for the other player")
    vals, tags = b.tab.tv_rooms.item(rid, "values"), b.tab.tv_rooms.item(rid, "tags")
    ctx.check("listed as locked: 'private' and the lock icon", "private" in str(vals[2]) and "closed" in tags,
              f"{vals} {tags}")
    asked = []
    b.tab.ask_string = lambda *a_, **k: asked.append(k.get("show")) or "not the password"
    b.tab.tv_rooms.selection_set(rid)
    t0 = time.time()
    b.press("join")
    ctx.wait(lambda: b.saw_status("wrong room password", t0), 10, "a wrong password is refused")
    ctx.check("the password is asked in a masked field", asked == ["*"], asked)
    ctx.check("nobody got in with it", (b.me or {}).get("status") == "idle" and
              len((a.client.my_room or {}).get("members") or ()) == 1, b.me)
    b.tab.ask_string = lambda *a_, **k: PRIVATE_PW
    t = time.time()
    b.press("join")
    mid = found_both(ctx, a, b, t)
    ctx.check("the room's match: ready check, opponent named", a.matches[mid].get("ready_check") and
              a.matches[mid].get("opponent_at_found") == "E2E Rex")
    accept(ctx, a, mid)
    accept(ctx, b, mid)
    started_both(ctx, a, b, mid)
    wait_fight(ctx, mid, (a, b), timeout=150)
    wait_results(ctx, mid, (a, b))
    row = match_row(ctx, mid, (a, b), "confirmed", "private room match")
    fps_check(ctx, row, (a, b))
    if ctx.run.netcode == "rollback":
        ctx.check("played with rollback", all((row.get(p.name) or {}).get("mode") == "rollback" for p in (a, b)),
                  [(row.get(p.name) or {}).get("mode") for p in (a, b)])
    text = srv.log_text()
    ctx.check("the password is nowhere in the server's log", PRIVATE_PW not in text and "Kuma Night" not in text,
              "found" if PRIVATE_PW in text else "")
    leave(ctx, a)
    leave(ctx, b)


@scenario("private_room_turns", "14 private rooms", suites=("quick", "lobby"),
          desc="a hidden room for 3 with an invite code (stub games): Copy invite code fills the launcher's field, "
               "never the clipboard; the others join with the code and nothing selected; three matches by 'winner "
               "stays'; no rematch vote")
def private_room_turns(ctx):
    _need_private_rooms()
    stub_server(ctx, T5L_ROOM_NEXT_SECONDS=2)
    a, b, c = (ctx.player(n, kind="stub") for n in ("E2E Ivy", "E2E Jon", "E2E Kai"))
    for p in (a, b, c):
        login(ctx, p)
    _create_room_window(a, size=3, access="Private (invite code)", hidden=True)
    ctx.wait(lambda: a.client.room_code, 10, "the room and its invite code")
    ctx.check("before Copy invite code the field is empty", a.tab.rooms_ui.code_var.get() == "")
    clip_before = ctx.run.root.clipboard_get()
    a.press("room_code")
    code = a.tab.rooms_ui.code_var.get()
    ctx.check("Copy invite code puts the code into the launcher's own field", code == a.client.room_code, code)
    ctx.check("... and nothing into the clipboard", ctx.run.root.clipboard_get() == clip_before)
    ctx.sleep(1.0)
    ctx.check("a hidden room is in nobody's list", not b.tab.tv_rooms.get_children() and
              not c.tab.tv_rooms.get_children())
    t_joins = time.time()     # the first match starts as soon as the second player is in, maybe before the third joined
    for p in (b, c):
        p.tab.tv_rooms.selection_remove(*p.tab.tv_rooms.selection())
        p.tab.ask_string = lambda *a_, **k: code            # (typed in from what the host shared)
        p.press("join")
        ctx.wait(lambda p=p: (p.client.my_room or {}).get("id") == a.client.my_room["id"], 10, f"{p.name} joins")
    line = ["E2E Ivy", "E2E Jon", "E2E Kai"]
    for k in range(3):
        t = t_joins if k == 0 else time.time()
        ctx.wait(lambda: sum(1 for p in (a, b, c) if latest(p, "match_found", t)) == 2, 30, f"room match {k + 1}")
        two = [p for p in (a, b, c) if latest(p, "match_found", t)]
        mid = latest(two[0], "match_found", t)["match"]
        names = sorted(p.name for p in two)
        ctx.check(f"match {k + 1}: the first two of the line play ({line[:2]})", names == sorted(line[:2]), names)
        for p in two:
            accept(ctx, p, mid)
        wait_results(ctx, mid, two, STUB_MATCH_SECONDS)
        m = two[0].matches[mid]
        ctx.check(f"match {k + 1}: confirmed, no rematch vote", m.get("status") == "confirmed" and
                  not m.get("rematch_window"), f"{m.get('status')} {m.get('rematch_window')}")
        p1 = two[0].name if m.get("slot") == 0 else two[1].name
        p2 = two[1].name if p1 == two[0].name else two[0].name
        winner = (p1, p2)[m["winner"]] if m.get("winner") is not None else None
        loser = p2 if winner == p1 else p1
        if winner is not None:                               # winner stays: the loser to the back of the line
            line.remove(loser)
            line.append(loser)
            line.remove(winner)
            line.insert(0, winner)
        ctx.note(f"match {k + 1}: {p1} vs {p2}, winner {winner}; line now {line}")
    for p in (a, b, c):
        p.press("leave") if p.action_on("leave") else None


@scenario("cross_build_pair", "13 1.1.3 integration", game=True, suites=("game", "net"),
          desc="one player on this run's build, the other on another build of the same game code (E2E_OTHER_EXE_DIR: "
               "its t5dr.exe [+ t5dr_game.dll]); the same code id, so the lobby pairs them: a match and two "
               "rematches must stay in sync with the same hashes -- the builds simulate the game alike")
def cross_build_pair(ctx):
    other = os.environ.get("E2E_OTHER_EXE_DIR")
    if not other or not os.path.isfile(os.path.join(other, "t5dr.exe")):
        raise Skip("no other build: E2E_OTHER_EXE_DIR names the folder of another t5dr.exe")
    game_server(ctx)
    a = ctx.player("E2E ThisBuild")
    b = ctx.player("E2E OtherBuild", exe_dir=other)
    ctx.note(f"{a.name}: {ctx.run.exe}; {b.name}: {other}")
    login(ctx, a)
    login(ctx, b)
    rows = _two_matches(ctx, a, b, "cross-build pair", rematches=2)
    ctx.note(f"final hashes: {[r[a.name]['result_file'].get('hash') for r in rows]}")


# ---------------------------------------------------------------------------- 1.1.5: sides and stages by choice
def _casual_wish(ctx, p, side, stage):
    """Set p's casual wishes in its Online tab the way a player does (docs/ONLINE.md "Sides and stages by choice"):
    side None (any) / 0 (P1) / 1 (P2), stage "random" or a stage key."""
    ui = p.tab.casual
    ui.refresh()
    ui.side_var.set(list(ui.side_cb.cget("values"))[{None: 0, 0: 1, 1: 2}[side]])
    names = list(ui.stage_cb.cget("values"))
    ui.stage_var.set(names[0] if stage == "random" else names[1 + ui.stages.index(stage)])
    ui.on_change()
    ctx.pump(0.5)
    ctx.check(f"{p.name}: wishes set in the launcher (side {side}, stage {stage})",
              (ui.side, ui.stage) == (side, stage), f"{ui.side}, {ui.stage}")


def _casual_challenge(ctx, a, b):
    """a challenges b in the players list, b accepts in the bar. -> (match id, b's challenge question)."""
    t = time.time()
    ctx.wait(lambda: a.action_on("challenge") and b.action_on("challenge"), 30, "both free to challenge")
    ctx.sleep(1.0)                       # (the wishes went out with the last pump; the challenge comes after them)
    a.tab.tv_players.selection_set(b.client.me["id"])
    a.press("challenge")
    if not ctx.wait(lambda: b.bar_button("Accept") is not None, 20, f"{b.name} gets {a.name}'s challenge"):
        raise Abort("no challenge")
    bar = b.tab.bar_text.get()
    b.click("Accept")
    if not ctx.wait(lambda: latest(a, "match_start", t) and latest(b, "match_start", t), 60,
                    "the accepted challenge starts on both PCs"):
        raise Abort("no match from the challenge")
    return latest(a, "match_start", t)["match"], bar


def _casual_play(ctx, a, b, mid, label):
    """The real match to its confirmed result, in sync (match_row: both results, the same hash, 0 mismatching
    frames). -> {name: the parsed game log segment}, read at once (a segment runs to the end of the log)."""
    if not wait_fight(ctx, mid, (a, b), timeout=150):
        raise Abort(f"{label}: no fight")
    wait_results(ctx, mid, (a, b))
    row = match_row(ctx, mid, (a, b), "confirmed", label)
    fps_check(ctx, row, (a, b))
    return {p.name: parse_segment(p.log_segment(mid)) for p in (a, b)}


def _casual_sides_stage(ctx, a, b, mid, segs, a_slot, stage, label):
    """The lobby's sides (match_start slot) against the games' (netplay "connected (host, P1)"), the lobby's stage
    against the stage both games fought on ("FIGHT START ... id <match>: ..., stage <id>"). -> the lobby's stage."""
    from e2e_flows import RE_FIGHT
    from t5lobby import fighters
    ma, mb = a.matches[mid], b.matches[mid]
    ctx.check(f"{label}: lobby sides {a.name} P{a_slot + 1}, {b.name} P{2 - a_slot}",
              (ma.get("slot"), mb.get("slot")) == (a_slot, 1 - a_slot), f"{ma.get('slot')} / {mb.get('slot')}")
    want = {a.name: ("host" if a_slot == 0 else "join", f"P{a_slot + 1}"),
            b.name: ("join" if a_slot == 0 else "host", f"P{2 - a_slot}")}
    got = {n: tuple((s["connected"] or (None, None, None))[:2]) for n, s in segs.items()}
    ctx.check(f"{label}: the games connected with those sides (a new netplay session)", got == want, str(got))
    lobby_stage = (ma.get("fight") or {}).get("stage")
    if stage is not None:
        ctx.check(f"{label}: match_start stage {stage} on both PCs",
                  lobby_stage == stage and (mb.get("fight") or {}).get("stage") == stage,
                  f"{lobby_stage} / {(mb.get('fight') or {}).get('stage')}")
    st = fighters.table().stage(lobby_stage) or {}
    fought = {}
    for n, s in segs.items():
        for ln in s["fight_start"]:
            m = RE_FIGHT.search(ln)
            if m and m.group(3).rstrip(":") == mid:
                fought[n] = int(m.group(5))
    ctx.check(f"{label}: both games fought on the lobby's stage ({lobby_stage} = id {st.get('id')})",
              len(fought) == 2 and all(v == st.get("id") for v in fought.values()), str(fought))
    return lobby_stage


@scenario("net_casual_choice", "6 netcode", game=True, suites=("game", "net"),
          desc="1.1.5 casual choices with real games: A challenges B wanting P2, both on Aurora Australis (lobby and "
               "games: A is P2, stage 27); Rematch: swap sides (a new session, A is P1); then B challenges A, both "
               "want P1 (coin flip), Ghetto Pit against Random (random between the two); every match in sync")
def net_casual_choice(ctx):
    if "casual_choice" not in features():
        raise Skip("no casual choices in this tree (casual-115)")
    import random as _random
    from t5lobby import fighters
    forced = bool(getattr(ctx.run, "stage", None))          # (run.py --stage overrides every stage: no stage checks)
    game_server(ctx)
    a = ctx.player("E2E CasA")
    b = ctx.player("E2E CasB")
    login(ctx, a)
    login(ctx, b)
    if not a.client.casual_ok():
        raise Skip("the lobby server has no casual choices")
    ctx.check("the launcher shows the side and stage choices", a.tab.casual.row.winfo_manager() == "grid")

    # 1. A challenges B: A wants P2, both want Aurora Australis (s27)
    _casual_wish(ctx, a, 1, "s27")
    _casual_wish(ctx, b, None, "s27")
    mid, bar = _casual_challenge(ctx, a, b)
    ctx.check("B's challenge question shows A's wishes", "wants to be P2 on Aurora Australis" in bar, bar)
    segs = _casual_play(ctx, a, b, mid, "challenge: A wants P2 on Aurora Australis")
    _casual_sides_stage(ctx, a, b, mid, segs, 1, None if forced else "s27", "challenge")
    ctx.note(f"match card: {a.tab.match_var.get()!r}")

    # 2. Rematch: swap sides -- A asks, B sees the offer with the sides swapped and says yes
    t = time.time()
    if not ctx.wait(lambda: a.bar_button("Rematch: swap sides") is not None, 25,
                    f"{a.name}: Rematch: swap sides after the casual match"):
        raise Abort("no Rematch: swap sides")
    a.click("Rematch: swap sides")
    ctx.wait(lambda: "with the sides swapped" in b.tab.bar_text.get() and b.bar_button("Rematch") is not None, 25,
             f"{b.name}: the offer says the sides are swapped")
    b.click("Rematch")
    if not ctx.wait(lambda: latest(a, "match_start", t) and latest(b, "match_start", t), 90,
                    "the swapped rematch starts on both PCs"):
        raise Abort("no swapped rematch")
    mid2 = latest(a, "match_start", t)["match"]
    ctx.check("swapped rematch: a new netplay session, not a rematch inside the running games",
              not a.matches[mid2].get("cont") and not b.matches[mid2].get("cont"),
              f"{a.matches[mid2].get('cont')} / {b.matches[mid2].get('cont')}")
    segs2 = _casual_play(ctx, a, b, mid2, "rematch: swap sides")
    _casual_sides_stage(ctx, a, b, mid2, segs2, 0, None if forced else "s27", "swapped rematch")
    for p in (a, b):
        leave(ctx, p)
    ctx.sleep(2.0)

    # 3. B challenges A: both want P1 (coin flip); A Ghetto Pit (s20), B Random (random between the two)
    _casual_wish(ctx, a, 0, "s20")
    _casual_wish(ctx, b, 0, "random")
    t = time.time()
    mid3, bar3 = _casual_challenge(ctx, b, a)
    ctx.check("A's challenge question shows B's wish", "wants to be P1" in bar3, bar3)
    segs3 = _casual_play(ctx, a, b, mid3, "both want P1, Ghetto Pit against Random")
    a_slot = a.matches[mid3].get("slot")
    ctx.check("coin flip: one of the two is P1, the other P2",
              a_slot in (0, 1) and b.matches[mid3].get("slot") == 1 - a_slot,
              f"{a_slot} / {b.matches[mid3].get('slot')}")
    if a_slot in (0, 1):
        stage = _casual_sides_stage(ctx, a, b, mid3, segs3, a_slot, None, "coin flip")
        if not forced:
            seed = latest(a, "match_start", t)["seed"]
            wishes = ("s20", fighters.RANDOM) if a_slot == 0 else (fighters.RANDOM, "s20")     # (P1's, P2's)
            pick = wishes[_random.Random((int(seed) ^ 0x5EED57A6) & 0xFFFFFFFF).randrange(2)]
            ctx.note(f"coin flip: {a.name} is P{a_slot + 1}; the match seed picks {pick!r}; the stage is {stage}")
            if pick == "s20":
                ctx.check("random between the two: the seed picked Ghetto Pit", stage == "s20", stage)
            else:
                ctx.check("random between the two: the seed picked Random, a stage from the pool",
                          stage in fighters.table().stage_pool(old_stages=True), stage)
    for p in (a, b):
        leave(ctx, p)


# ---------------------------------------------------------------------------- 1.1.9: always left (casual only)
RE_AL_TRACE = re.compile(r"\[always-left\] trace (\d+) mirrored=(\d) P1 (-?\d+) (-?\d+) P2 (-?\d+) (-?\d+) dist (\d+)")


def _al_script(path, frames=30000):
    """'Always left' test presses (T5_NET_SCRIPT, netplay frames): the pad's RIGHT held all the time, nothing else.
    (Until 1.2.0 also an attack every 24 frames: held back + Square is a forward-lunging move for many fighters --
    Heihachi, Yoshimitsu, Devil Jin --, so the first step of an unmirrored P2 was a lunge towards the opponent after
    less than 100 units of walking back whenever the fight began just before an attack: 2 of 3 runs at the 1.2.0 gate.)"""
    with open(path, "w") as f:
        f.write(f"0 {frames} 0x20\n")
    return path


def _al_fight(ctx, p, mid):
    """p's game log of match mid: (fights shown mirrored, [(trace n, mirrored, distance)] of its fight)."""
    lines = p.log_segment(mid)
    mirrored = sum(("always left: " in ln or "screen side: " in ln) and "the fight is shown mirrored" in ln
                   for ln in lines)       # (1.2.0 logs "screen side: ...")
    trace = [(int(m.group(1)), int(m.group(2)), int(m.group(7))) for m in map(RE_AL_TRACE.search, lines) if m]
    return mirrored, trace


def _al_places(ctx, p, mid):
    """p's game log of match mid: [(trace n, P1 x, P1 z, P2 x, P2 z)] of its fight (T5_ALWAYS_LEFT_TRACE)."""
    return [(int(m.group(1)), int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6)))
            for m in map(RE_AL_TRACE.search, p.log_segment(mid)) if m]


def al_first_step(places, slot, samples=30, min_move=100):
    """Which way A (P1 for slot 0, P2 for slot 1) went while it held the pad's RIGHT: +1 towards the opponent, -1
    away, 0 when it moved less than min_move. A's displacement along the line to where the opponent stood, from the
    first placed line (a round start is about 2000 apart) to the line `samples` later (30 trace lines = 600
    frames, ~10 s; the last line if the fight is shorter). The script holds RIGHT and nothing else, so A walks
    the whole time. Not the first step (1.1.9-1.2.0 gate): with the 1.2.0 intro skip the fighters are first
    traced at their intro places and then set to the round start, a jump of a few hundred units that is not a
    step; and while the script still attacked, held back + Square lunged forward for many fighters."""
    placed = [r for r in places if abs(r[1] - r[3]) + abs(r[2] - r[4]) >= 1500]
    if not placed:
        return 0
    rows = places[places.index(placed[0]):]
    _n, x1, z1, x2, z2 = rows[0]
    ax, az, ox, oz = (x1, z1, x2, z2) if slot == 0 else (x2, z2, x1, z1)
    _n, p1x, p1z, p2x, p2z = rows[min(samples, len(rows) - 1)]
    nx, nz = (p1x, p1z) if slot == 0 else (p2x, p2z)
    dx, dz = nx - ax, nz - az
    if (dx * dx + dz * dz) ** 0.5 < min_move:
        return 0
    return 1 if dx * (ox - ax) + dz * (oz - az) > 0 else -1


def _al_direction(ctx, places, slot, towards, label):
    """Where A went while it held the pad's RIGHT (al_first_step): towards the opponent on a mirrored P2 screen
    (the game's LEFT for P2) or as P1, away as an unmirrored P2."""
    if len(places) < 10:
        ctx.check(f"{label}: the fighters' places traced", False, f"{len(places)} trace lines")
        return
    step = al_first_step(places, slot)
    want = 1 if towards else -1
    ctx.check(f"{label}: A's RIGHT walks A {'towards' if towards else 'away from'} the opponent (first 10 s)",
              step == want, {1: "towards", -1: "away", 0: "A never moved 100 from its start"}[step])


@scenario("net_always_left", "6 netcode", game=True, suites=("game", "net"),
          desc="1.1.9 'Always see me on the left', casual only: both players tick it under the Online tab's casual choices; "
               "A (wants P2) challenges B: A's game shows the fight mirrored, B's never, and A's held RIGHT walks A "
               "towards B on A's mirrored screen (the game's LEFT for P2); 0 mismatching frames. Then Quick matches "
               "until A is P2: never mirrored, A's RIGHT walks away (the game's own sides); pictures of A's game")
def net_always_left(ctx):
    if "casual_choice" not in features():
        raise Skip("no casual choices in this tree")
    ctx.own_always_left = True      # sets (and checks) its own casual / Quick sides: run.py's E2E_ALWAYS_LEFT=1 stays out
    game_server(ctx)
    shots = os.path.join(ctx.dir, "shots_A")
    os.makedirs(shots, exist_ok=True)
    idle = os.path.join(ctx.dir, "idle.txt")
    open(idle, "w").close()
    a = ctx.player("E2E LeftA", env={"T5_NET_SCRIPT": _al_script(os.path.join(ctx.dir, "right.txt")),
                                     "T5_ALWAYS_LEFT_TRACE": "1", "LD_SURF_DUMP": shots,
                                     "LD_SURF_DUMP_GATE": os.path.join(shots, "gate.txt"),
                                     "T5_DF_SHOT": "++240,++600"})
    b = ctx.player("E2E LeftB", env={"T5_NET_SCRIPT": idle, "T5_ALWAYS_LEFT_TRACE": "1"})
    login(ctx, a)
    login(ctx, b)
    if not a.client.casual_ok():
        raise Skip("the lobby server has no casual choices")
    for p in (a, b):               # the checkbox at the end of the casual row, as a player ticks it
        ui = p.tab.casual
        ui.refresh()
        if ui.left_var.get() != "left":          # (1.2.0: "Screen side" dealt / left / right; left = the old tick)
            ui.left_check.invoke()
        ctx.check(f"{p.name}: Screen side 'left' chosen in the Online tab, saved in the settings",
                  ui.left_var.get() == "left" and p.app.settings.get("always_left") is True,
                  f"{ui.left_var.get()} / {p.app.settings.get('screen_side')} / {p.app.settings.get('always_left')}")

    # 1. a casual challenge, A is P2: mirrored on A's PC only
    _casual_wish(ctx, a, 1, "random")
    _casual_wish(ctx, b, None, "random")
    mid, _bar = _casual_challenge(ctx, a, b)
    _casual_play(ctx, a, b, mid, "casual challenge, A is P2")
    ctx.check("casual: A is P2", a.matches[mid].get("slot") == 1, str(a.matches[mid].get("slot")))
    ma, ta = _al_fight(ctx, a, mid)
    mb, _tb = _al_fight(ctx, b, mid)
    ctx.check("casual: A's game (P2) showed the fight mirrored", ma > 0, f"{ma} mirrored fight(s)")
    ctx.check("casual: B's game (P1, option on too) never mirrored", mb == 0, f"{mb} mirrored fight(s)")
    ctx.check("casual: the trace says mirrored on A's PC", any(m for _n, m, _d in ta), f"{len(ta)} lines")
    _al_direction(ctx, _al_places(ctx, a, mid), 1, True, "casual, A mirrored P2")
    for p in (a, b):
        leave(ctx, p)
    ctx.sleep(2.0)
    # (1.2.0: a challenge is a FT1 casual set; a draw (these idle fights often end 1-1) starts its next game by
    # itself: leave the set, between the games or in its next game, before the Quick part)
    if not ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 1, fail=False):
        for p in (a, b):
            try:
                p.client.leave_set()
            except Exception as e:          # (no set going on that side any more)
                ctx.note(f"{p.name}: leave_set: {e}")
    ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 60, "Quick is on again for both")

    # 2. Quick matches (not casual): never mirrored; until A is P2 (the coin), at most four
    for k in range(4):
        mid = queue_match(ctx, a, b, "quick")
        if not wait_fight(ctx, mid, (a, b), timeout=150):
            raise Abort("quick: no fight")
        wait_results(ctx, mid, (a, b))
        match_row(ctx, mid, (a, b), "confirmed", f"quick {k + 1}")
        slot = a.matches[mid].get("slot")
        ma, ta = _al_fight(ctx, a, mid)
        mb, _tb = _al_fight(ctx, b, mid)
        ctx.check(f"quick {k + 1}: neither game mirrored (A is P{slot + 1}, both have the option on)",
                  ma == 0 and mb == 0, f"A {ma}, B {mb}")
        _al_direction(ctx, _al_places(ctx, a, mid), slot, slot == 0, f"quick {k + 1}, A is P{slot + 1}, not mirrored")
        for p in (a, b):
            leave(ctx, p)
        ctx.wait(lambda: a.action_on("quick") and b.action_on("quick"), 30, "free for the next pairing")
        ctx.sleep(1.0)
        if slot == 1:
            break
    else:
        ctx.note("the coin made A P1 in all four Quick matches: the 'not mirrored as P2' case was not reached")
    ctx.note(f"pictures of A's game (T5_DF_SHOT ++240,++600): {shots}")


# ============================================================================== 15. 1.2.0 opt-in features
def _admin(ctx, *args):
    """python -m t5lobby.server.admin --db <this scenario's database> ARGS (the operator's tool)."""
    from e2e_harness import LOBBY
    r = subprocess.run([sys.executable, "-m", "t5lobby.server.admin", "--db", ctx.server.db] + list(args), cwd=LOBBY,
                       env=dict(os.environ, PYTHONPATH=LOBBY), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=60, creationflags=core.CREATE_NO_WINDOW if core.IS_WIN else 0)
    return r.returncode, r.stdout + r.stderr


def _db_privacy_texts(db):
    """(raw bytes of the database file and its -wal, every text/blob value of a consistent snapshot as one string).
    The snapshot is taken with SQLite's backup API, which reads through the WAL."""
    import sqlite3
    raw = b""
    for path in (db, db + "-wal"):
        try:
            with open(path, "rb") as f:
                raw += f.read()
        except OSError:
            pass
    src = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=10)
    snap = sqlite3.connect(":memory:")
    try:
        src.backup(snap)
        parts = []
        for (table,) in snap.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall():
            for row in snap.execute(f'SELECT * FROM "{table}"'):
                for v in row:
                    if isinstance(v, bytes):
                        parts.append(v.decode("utf-8", "replace"))
                    elif isinstance(v, str):
                        parts.append(v)
        return raw, chr(10).join(parts)
    finally:
        src.close()
        snap.close()


def _filter_term():
    """A term of the server's own list, read at run time (this file never spells one)."""
    from e2e_harness import LOBBY
    path = os.path.join(LOBBY, "t5lobby", "server", "data", "chat_filter_terms.json")
    with open(path, encoding="utf-8") as f:
        terms = json.load(f)["terms"]
    return next(e["term"] for e in terms if e.get("match", "word") == "word" and e["term"].isascii()
                and e["term"].isalpha())


class _Entry:
    """The chat entry as complete_mention() sees it (cursor position only)."""

    def __init__(self, n):
        self.n = n

    def index(self, _what):
        return self.n

    def icursor(self, n):
        self.n = n


@scenario("chat_private_120", "15 1.2.0 opt-in", suites=("quick", "lobby"),
          desc="1.2.0 chat (stub players): DEV badge granted by the admin tool shows in the roster and chat; an "
               "@mention reaches only its target; a private message A->B and back, unread for B, nothing for C; A "
               "reports 2 of 4 lines and only those reach the moderator inbox; the chat filter blocks a listed term "
               "in lobby chat, private chat and a guest name")
def chat_private_120(ctx):
    if not {"private_chat", "badges", "mentions"}.issubset(features()):
        raise Skip("this tree has no 1.2.0 chat")
    stub_server(ctx)
    a = ctx.player("E2E Dev", kind="stub", password="dev-pass-123")
    login(ctx, a, "register")
    a.logout(forget=True)
    ctx.wait(lambda: a.tab.client is None, 10, "A logged out")
    code, out = _admin(ctx, "badge", "E2E Dev", "dev")
    ctx.require("admin: badge E2E Dev dev", code == 0, out.strip())
    login(ctx, a, "account")
    b = ctx.player("E2E Bea", kind="stub")
    c = ctx.player("E2E Cal", kind="stub")
    login(ctx, b)
    login(ctx, c)
    ctx.wait(lambda: any(p["name"] == "E2E Dev" for p in b.client.players), 10, "B sees A in the roster")
    row = next(p for p in b.client.players if p["name"] == "E2E Dev")
    ctx.check("roster: A carries the DEV badge from the server", row.get("badge") == "dev", row.get("badge"))
    ctx.wait(lambda: b.tab.tv_players.exists(row["id"]), 10, "A's row in B's player list")
    shown = str(b.tab.tv_players.item(row["id"], "values")[0])
    ctx.check("player list: A's name shows DEV", "DEV" in shown and shown.startswith("E2E Dev"), shown)
    crow = next((p for p in b.client.players if p["name"] == "E2E Cal"), {})
    ctx.check("player list: a guest has no badge", not crow.get("badge"), crow.get("badge"))

    # mentions: Tab completes from the roster, the server resolves the target, only A is mentioned
    b.tab.chat_var.set("hello @e2e d")
    ev = type("E", (), {"widget": _Entry(len("hello @e2e d"))})()
    b.tab.complete_mention(ev)
    ctx.check("Tab completes @e2e d to the roster name", b.tab.chat_var.get() == "hello @E2E Dev ", b.tab.chat_var.get())
    t0 = time.time()
    b.tab.chat_var.set(b.tab.chat_var.get() + "are you there?")
    b.tab.do_chat()
    ctx.wait(lambda: a.events_of("chat", t0) and c.events_of("chat", t0), 10, "the chat line reaches A and C")
    ea, ec = a.events_of("chat", t0)[-1], c.events_of("chat", t0)[-1]
    ctx.check("A is mentioned (server ids)", a.tab._chat_mentions_me(ea), ea.get("mentions"))
    ctx.check("C is not mentioned", not c.tab._chat_mentions_me(ec), ec.get("mentions"))
    ctx.check("A's chat log marks the line as a mention", bool(a.tab.chat_log.tag_ranges("chat_mention")))
    t1 = time.time()
    a.tab.chat_var.set("dev line")
    a.tab.do_chat()
    ctx.wait(lambda: b.events_of("chat", t1), 10, "A's chat line reaches B")
    ctx.check("chat: A's line carries the DEV badge", b.tab._player_badge(b.events_of("chat", t1)[-1]["from"]) == "dev",
              b.events_of("chat", t1)[-1].get("from"))

    # private messages
    pa, pb = a.tab.private_chat, b.tab.private_chat
    ctx.check("private chat is available on both", pa.available() and pb.available())
    a.tab.tv_players.selection_set(next(p["id"] for p in a.client.players if p["name"] == "E2E Bea"))
    pa.selected_player()
    ctx.check("A's private window opened for B (from the player list)", pa.window is not None and pa.name == "E2E Bea",
              pa.name)
    t2 = time.time()
    for k, text in enumerate(("pm one", "pm two", "pm three")):
        pa.text.set(text)
        pa.send()
        ctx.wait(lambda k=k: len(b.events_of("private_message", t2)) >= k + 1, 10, f"B gets private line {k + 1}")
    row_b = pb.model.rows.get("e2e dev") or {}
    ctx.check("B: a conversation with A, 3 unread", row_b.get("unread") == 3, row_b.get("unread"))
    pb.show("E2E Dev")
    pb.text.set("pm reply")
    pb.send()
    ctx.wait(lambda: a.events_of("private_message", t2), 10, "A gets B's reply")
    ctx.wait(lambda: len((pa.model.rows.get("e2e bea") or {}).get("lines") or ()) == 4, 10, "A's view has 4 lines")
    ctx.check("C got no private message", not c.events_of("private_message", t2))

    # report 2 of the 4 lines A sees (A's 'pm two' and B's reply), never the rest
    pa.draw()
    texts = [pa.lines.get(i) for i in range(pa.lines.size())]
    want = [i for i, s in enumerate(texts) if s.endswith(": pm two") or s.endswith(": pm reply")]
    ctx.require("A's view lists the lines", len(want) == 2, texts)
    pa.lines.selection_clear(0, "end")
    for i in want:
        pa.lines.selection_set(i)
    a.tab.ask_yes_no = lambda *a_, **k: True
    t3 = time.time()
    pa.report()
    ctx.wait(lambda: a.saw_status("Report sent", t3), 10, "A: 'Report sent to moderators.'")
    code, out = _admin(ctx, "private-reports", "--json")
    try:
        reports = json.loads(out)
    except ValueError:
        reports = []
    ctx.check("moderator inbox: one report", code == 0 and len(reports) == 1, out[:300])
    if reports:
        got = sorted(line["text"] for line in reports[0]["lines"])
        ctx.check("the report holds exactly the 2 selected lines", got == ["pm reply", "pm two"], got)
        ctx.check("reporter A, peer B", reports[0]["reporter_name"] == "E2E Dev" and
                  reports[0]["peer_name"] == "E2E Bea", f"{reports[0]['reporter_name']} {reports[0]['peer_name']}")
    # (review optin-check-120 P2) the server runs SQLite in WAL mode: a fresh write may sit in t5lobby.db-wal only, so
    # the main file alone proves nothing. Read the raw bytes of the file and its WAL, and a consistent snapshot through
    # SQLite; the reported lines must be found (positive control), the unreported ones nowhere.
    raw, rows_text = _db_privacy_texts(ctx.server.db)
    ctx.check("the database snapshot holds the reported lines (the check can see the database)",
              "pm reply" in rows_text and "pm two" in rows_text, len(rows_text))
    for line in ("pm one", "pm three"):
        ctx.check(f"unreported line {line!r} is not in the database (file, WAL, rows)",
                  line.encode() not in raw and line not in rows_text)

    # chat filter (the server's list, read at run time)
    term = _filter_term()
    t4 = time.time()
    b.tab.chat_var.set(f"you are a {term}")
    b.tab.do_chat()
    ctx.wait(lambda: b.saw_status("blocked", t4), 10, "lobby chat with a listed term: B told it was blocked")
    ctx.sleep(1.0)
    ctx.check("... and nobody got it", not [e for e in a.events_of("chat", t4) + c.events_of("chat", t4)
                                            if term in e.get("text", "")])
    t5 = time.time()
    pb.text.set(f"{term} again")
    pb.send()
    ctx.wait(lambda: b.saw_status("blocked", t5), 10, "private message with a listed term: blocked")
    ctx.sleep(1.0)
    ctx.check("... and A got nothing", not a.events_of("private_message", t5))
    g = ctx.player("E2E " + term.capitalize(), kind="stub", tag="badname")
    t6 = time.time()
    g.login_guest()
    ctx.wait(lambda: g.saw_status("not allowed|blocked", t6), 10, "guest name with a listed term: refused")
    ctx.check("... not logged in", not g.logged_in())
    for p in (a, b):
        if p.tab.private_chat.window is not None:
            p.tab.private_chat.close()


class _ShotSampler:
    """RSX_TEST_BB_SHOT (patch 0038): asks the game for a picture of its backbuffer (after the overlay, i.e. what the
    window shows) about every `gap` seconds; keeps (wall time, path). The pictures stay in the run folder (build/)."""

    def __init__(self, d, gap=0.5):
        import threading
        self.dir, self.gap = d, gap
        os.makedirs(d, exist_ok=True)
        self.req = os.path.join(d, "req.txt")
        self.shots = []
        self.stop = False
        self.thread = threading.Thread(target=self._run, name="bb-shots", daemon=True)
        self.thread.start()

    def _run(self):
        k = 0
        while not self.stop:
            if not os.path.exists(self.req):
                if self.shots and not os.path.exists(self.shots[-1][1]):
                    self.shots.pop()           # (the game was not running: the request was taken by nobody)
                k += 1
                path = os.path.join(self.dir, f"s{k:05d}.ppm")
                with open(self.req + ".tmp", "w") as f:
                    f.write(path)
                os.replace(self.req + ".tmp", self.req)
                self.shots.append((time.time(), path))
            time.sleep(self.gap)

    def close(self):
        self.stop = True
        self.thread.join(5)


def _cover_kind(path):
    """'cover' (black with the small 'Connecting...' text), 'black' (nothing at all), 'picture' (anything else), or
    None (no file)."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return None
    try:
        import numpy as np
        parts = data.split(b"\n", 3)          # P6 / w h / 255 / pixels (the runtime writes no comments)
        w, h = (int(x) for x in parts[1].split())
        px = np.frombuffer(parts[3], dtype=np.uint8)[: w * h * 3].reshape(h, w, 3)
    except Exception:              # noqa: BLE001
        return None
    bright = px.max(axis=2)
    dark = float((bright < 24).mean())
    lit = bright > 160
    if dark > 0.985 and lit.any():
        ys, xs = np.nonzero(lit)
        # the text sits in the middle (canvas 1280x720: x 640, y 352): every lit pixel within the centre band
        if abs(ys.mean() / h - 0.49) < 0.08 and abs(xs.mean() / w - 0.5) < 0.1:
            return "cover"
    if dark > 0.999:
        return "black"
    return "picture"


def _cover_checks(ctx, p, sampler, first_fight_at, label, expect_cover=False):
    """The online start's pictures (backbuffer shots every 0.5 s). Default (owner decision 1.2.0): no Connecting cover
    at all -- the game's own logos / movie / title, the select and the game's own loading picture before the fight
    are seen. expect_cover (a T5_ONLINE_FAST_BOOT=1 start): the cover from the first picture to the reveal."""
    rows = [(t, _cover_kind(path), path) for t, path in sampler.shots]
    rows = [r for r in rows if r[1] is not None]
    kinds = {"cover": "C", "black": "b", "picture": "P"}
    seq = "".join(kinds[k] for _t, k, _p in rows)
    ctx.note(f"{label}: {p.name}: {len(rows)} pictures, sequence {seq[:400]}")
    if not expect_cover:
        ctx.check(f"{label}: {p.name}: no Connecting cover in any picture (default off)", bool(rows) and "C" not in seq,
                  seq[:200])
        boot = [r for r in rows if r[0] < first_fight_at - 6.0]
        ctx.check(f"{label}: {p.name}: the game's own boot / title / select screens are seen before the fight",
                  any(k == "picture" for _t, k, _p in boot), "".join(kinds[k] for _t, k, _p in boot)[:200])
        # FIGHT START is the game mode's start: the game's loading picture and the fight's intro follow (the cover
        # used to hide ~5 s of them)
        loading = [r for r in rows if first_fight_at - 1.0 <= r[0] <= first_fight_at + 6.0]
        ctx.check(f"{label}: {p.name}: the game's own loading picture is seen around FIGHT START",
                  any(k == "picture" for _t, k, _p in loading), "".join(kinds[k] for _t, k, _p in loading))
        proof = [r[2] for r in boot if r[1] == "picture"][:2] + [r[2] for r in loading if r[1] == "picture"][:3]
        ctx.note(f"{label}: {p.name}: proof pictures (build/ only): {proof}")
        return rows
    first_pic = next((i for i, r in enumerate(rows) if r[1] == "picture"), None)
    ctx.check(f"{label}: {p.name}: the first pictures are the Connecting cover", rows and rows[0][1] == "cover",
              seq[:40])
    ctx.check(f"{label}: {p.name}: the cover goes away (no hang under it)", first_pic is not None,
              f"{len(rows)} pictures, none uncovered")
    if first_pic is not None:
        before = rows[:first_pic]
        ctx.check(f"{label}: {p.name}: until the reveal only the cover was shown (no title, logo or movie)",
                  all(k in ("cover", "black") for _t, k, _p in before), seq[:first_pic + 1])
        reveal_at = rows[first_pic][0]
        ctx.note(f"{label}: {p.name}: revealed {reveal_at - rows[0][0]:.1f} s after the first picture, "
                 f"{reveal_at - first_fight_at:+.1f} s from FIGHT START; picture {rows[first_pic][2]}")
        # DIRECTFIGHT.md "Online startup presentation": the interactive select is shown, the automatic confirm,
        # the fight's loading and the intros are covered again, the fight from phase 17 on stays visible.
        fight = [(t, k) for t, k, _p in rows if t >= first_fight_at]
        shown = next((t for t, k in fight if k == "picture"), None)
        ctx.check(f"{label}: {p.name}: the fight becomes visible after FIGHT START", shown is not None,
                  "".join({"cover": "C", "black": "b", "picture": "P"}[k] for _t, k in fight)[:80])
        if shown is not None:
            ctx.note(f"{label}: {p.name}: covered {shown - first_fight_at:.1f} s from FIGHT START (loading, intros)")
            after = [k for t, k in fight if shown <= t < shown + 15]
            ctx.check(f"{label}: {p.name}: no cover again in the first 15 s of the visible fight",
                      "cover" not in after, "".join({"cover": "C", "black": "b", "picture": "P"}[k] for k in after))
    return rows


def _casual_set(ctx, a, b, mid, label, max_games=4):
    """Follow a casual first-to set with real games until its set_end. -> (set_end of a, [match ids])."""
    t0 = min(p.matches.get(mid, {}).get("started") or time.time() for p in (a, b))
    mids = [mid]
    for k in range(max_games):
        if not wait_fight(ctx, mid, (a, b), timeout=150):
            raise Abort(f"{label} game {k + 1}: no fight")
        wait_results(ctx, mid, (a, b))
        match_row(ctx, mid, (a, b), "confirmed", f"{label} game {k + 1}")
        if ctx.wait(lambda: a.events_of("set_end", t0) and b.events_of("set_end", t0), 3.0):
            break
        since = max(p.matches[mid].get("result") or 0 for p in (a, b)) - 0.5
        if not ctx.wait(lambda: latest(a, "match_start", since) and latest(b, "match_start", since), 60,
                        f"{label}: game {k + 2} starts by itself"):
            raise Abort(f"{label}: the set's next game did not start")
        mid = latest(a, "match_start", since)["match"]
        mids.append(mid)
    ctx.wait(lambda: a.events_of("set_end", t0) and b.events_of("set_end", t0), 30, f"{label}: the set ends")
    return latest(a, "set_end", t0) or {}, mids


def _game_lines(p, pattern):
    rx = re.compile(pattern)
    out = []
    for g in p.games:
        try:
            with open(g.log_path, encoding="utf-8", errors="replace") as f:
                out += [ln for ln in f.read().splitlines() if rx.search(ln)]
        except (OSError, TypeError):
            pass
    return out


@scenario("ft_sets_120", "15 1.2.0 opt-in", suites=("quick", "lobby"),
          desc="casual first-to sets FT1/2/3/5/10 through a challenge (stub games, planned winners): each set ends "
               "after the winner's N-th game with one result per game, the next game starts by itself, no rematch vote "
               "inside the set")
def ft_sets_120(ctx):
    if "casual_sets" not in features():
        raise Skip("no casual sets in this tree")
    from t5lobby.i18n import t as _t
    stub_server(ctx, T5L_SET_NEXT_SECONDS=1)
    # P1 wins every game (T5_STUB_WINNERS counts this stub process's games across all the sets): FTn = n-0 in n games
    w = {"T5_STUB_WINNERS": "0"}
    a = ctx.player("E2E Fta", kind="stub", env=w)
    b = ctx.player("E2E Ftb", kind="stub", env=w)
    login(ctx, a)
    login(ctx, b)
    for n in (1, 2, 3, 5, 10):
        ui = a.tab.casual
        ui.refresh()
        ui.set_var.set(_t("FT{wins}", wins=n))
        ui.on_set_change()
        ctx.check(f"FT{n}: chosen in A's casual row", a.client.casual_first_to == n, a.client.casual_first_to)
        mid, bar = _casual_challenge(ctx, a, b)
        ctx.check(f"FT{n}: B's challenge card names the set", f"FT{n}" in bar, bar)
        ea, eb, seen = _stub_set(ctx, a, b, mid, f"FT{n}", games_max=n + 2, timeout=60)
        slot = a.matches[mid].get("slot")
        mine = [n, 0] if slot == 0 else [0, n]
        ctx.check(f"FT{n}: set ended {mine[0]}-{mine[1]} for A after {n} games",
                  ea.get("wins") == mine and ea.get("games") == n, f"{ea.get('wins')} in {ea.get('games')}")
        ctx.check(f"FT{n}: every game has one confirmed result", len(seen) == n and
                  all(s[1] == "confirmed" for s in seen), seen)
        ctx.check(f"FT{n}: games after the first continued in the running games", all(s[3] for s in seen[1:]), seen)
        votes = []
        for (m1, *_x), (m2, *_y) in zip(seen, seen[1:]):
            lo, hi = a.matches[m1].get("result") or 0, a.matches[m2].get("started") or 0
            votes += [lb for ts, _t2, lbs in getattr(a, "bars", []) if lo - 0.5 <= ts <= hi for lb in lbs
                      if lb.startswith("Rematch") or lb.startswith(_t("Rematch"))]
        ctx.check(f"FT{n}: no rematch vote between the games of the set", not votes, votes)
        for p in (a, b):
            leave(ctx, p)
        ctx.wait(lambda: a.action_on("challenge") and b.action_on("challenge"), 30, f"FT{n}: both free again")


@scenario("room_tables_120", "15 1.2.0 opt-in", game=True, suites=("game",),
          desc="a community room 'several matches at once' for 4: two real games at table 1 and two stub games at "
               "table 2 play at the same time; both tables' matches confirmed, the real one in sync; each table's "
               "players only; no classic rematch vote")
def room_tables_120(ctx):
    _room_tables(ctx, real=True)


@scenario("room_tables_stub_120", "15 1.2.0 opt-in", suites=("quick", "lobby"),
          desc="the same room with 'several matches at once' for 4, all stub games: two tables play at once, both "
               "matches confirmed, each table's players only, no classic rematch vote")
def room_tables_stub_120(ctx):
    _room_tables(ctx, real=False)


def _room_tables(ctx, real):
    if "room_tables" not in features():
        raise Skip("no room tables in this tree")
    from t5lobby.i18n import t as _t
    (game_server if real else stub_server)(ctx, T5L_ROOM_NEXT_SECONDS=3)
    kind = "real" if real else "stub"
    a = ctx.player("E2E TabA", char="jin", kind=kind, **({} if real else {"env": {"T5_STUB_SECONDS": "40"}}))
    b = ctx.player("E2E TabB", char="paul", kind=kind, **({} if real else {"env": {"T5_STUB_SECONDS": "40"}}))
    # a stub "second" is slow under load (25 took ~91 s in a room, longer than the real 1-round match at table 1):
    # short stubs next to real games so table 2 really ends while table 1 still fights
    short = "8" if real else "25"
    c = ctx.player("E2E TabC", kind="stub", env={"T5_STUB_SECONDS": short})
    d = ctx.player("E2E TabD", kind="stub", env={"T5_STUB_SECONDS": short})
    for p in (a, b, c, d):
        login(ctx, p)
    p_ = a
    p_.press("room")
    w = p_.tab.rooms_ui.window
    if w is None:
        raise Abort("Create room opened no window")
    w.vars["size"].set("4")
    w.vars["mode"].set(_t("Several matches at once"))
    w.vars["access"].set(_t("Anybody"))
    w.create_button.invoke()
    ctx.wait(lambda: (a.client.my_room or {}).get("mode") == "tables", 10, "the table room is made")
    rid = a.client.my_room["id"]
    t0 = time.time()
    for p in (b, c, d):
        ctx.wait(lambda p=p: p.tab.tv_rooms.exists(rid), 10, f"{p.name} sees the room")
        p.tab.tv_rooms.selection_set(rid)
        p.press("join")
        ctx.wait(lambda p=p: (p.client.my_room or {}).get("id") == rid, 10, f"{p.name} joins")
        if p is b:
            ctx.sleep(1.0)
    ctx.wait(lambda: all(latest(p, "match_found", t0) for p in (a, b, c, d)), 40, "both tables find a match")
    mids = {p.name: latest(p, "match_found", t0)["match"] for p in (a, b, c, d)}
    ctx.check("table pairs: A with B, C with D", mids["E2E TabA"] == mids["E2E TabB"] and
              mids["E2E TabC"] == mids["E2E TabD"] and mids["E2E TabA"] != mids["E2E TabC"], mids)
    m1, m2 = mids["E2E TabA"], mids["E2E TabC"]
    for p in (a, b, c, d):
        if p.bar_button("Accept") is not None or ctx.wait(lambda p=p: p.bar_button("Accept") is not None, 15,
                                                         fail=False):
            p.click("Accept")
    started_both(ctx, a, b, m1, 60)
    started_both(ctx, c, d, m2, 60)
    both = all(p.matches.get(m, {}).get("started") for p, m in ((a, m1), (c, m2)))
    ctx.check("both tables' matches started", both)
    room = a.client.my_room or {}
    tabs = room.get("tables") or []
    ctx.note(f"tables while playing: {[{k: v for k, v in tb.items() if k in ('id', 'players', 'match')} for tb in tabs]}")
    ctx.check("the room lists two tables with a match each", len([tb for tb in tabs if tb.get("match")]) == 2, tabs)
    wait_results(ctx, m2, (c, d), 120)
    ctx.check("table 2 (stub) confirmed while table 1 still plays",
              c.matches[m2].get("status") == "confirmed" and not a.matches.get(m1, {}).get("status"),
              f"{c.matches[m2].get('status')} / table 1 {a.matches.get(m1, {}).get('status')}")
    # sit the stub table out, so it does not start its next match beside the real game's end
    for p in (c, d):
        try:
            p.client.room_line(False)
        except Exception as e:     # noqa: BLE001
            ctx.note(f"{p.name}: room_line: {e}")
    if real:
        wait_fight(ctx, m1, (a, b), timeout=150)
        wait_results(ctx, m1, (a, b))
        row = match_row(ctx, m1, (a, b), "confirmed", "table 1 (real games)")
        fps_check(ctx, row, (a, b))
    else:
        wait_results(ctx, m1, (a, b), 120)
        ctx.check("table 1 confirmed", a.matches[m1].get("status") == "confirmed", a.matches[m1].get("status"))
    ctx.check("no classic rematch vote at a table", not a.saw_bar("Rematch", t0) and not b.saw_bar("Rematch", t0),
              [a.bar_labels(), b.bar_labels()])
    for p in (a, b):
        try:
            p.client.room_line(False)
        except Exception as e:     # noqa: BLE001
            ctx.note(f"{p.name}: room_line: {e}")
    for p in (a, b, c, d):
        if p.action_on("leave"):
            p.press("leave")


@scenario("casual_120_pair", "15 1.2.0 opt-in", game=True, suites=("game",),
          desc="one real pair: A challenges B with an FT2 set and input delay 5 (A's setting), A plays 'Always "
               "right', B 'Always left', A's replays go to a chosen folder with a Unicode name; no Connecting cover "
               "(default off: the game's own boot, title, select and loading pictures on both PCs, backbuffer "
               "pictures); every game confirmed and in sync, "
               "both games used delay 5, the replays in the Unicode folder play back identical")
def casual_120_pair(ctx):
    if not {"casual_sets", "input_delay8"}.issubset(features()):
        raise Skip("no 1.2.0 casual sets in this tree")
    from t5lobby.i18n import t as _t
    game_server(ctx, T5L_SET_NEXT_SECONDS=4)
    rdir = os.path.join(ctx.dir, "Replays Ümläut 日本 Записи")
    os.makedirs(rdir, exist_ok=True)
    sa = _ShotSampler(os.path.join(ctx.dir, "shots_A"))
    sb = _ShotSampler(os.path.join(ctx.dir, "shots_B"))
    try:
        a = ctx.player("E2E Uma", char="jin", env={"RSX_TEST_BB_SHOT": sa.req})
        b = ctx.player("E2E Vic", char="paul", env={"RSX_TEST_BB_SHOT": sb.req})
        a.app.settings["replay_dir"] = rdir
        a.app.settings["screen_side"] = "right"
        b.app.settings["screen_side"] = "left"
        for p in (a, b):
            p.app.settings.save()
        ctx.check("A: the chosen replay folder is accepted", os.path.normcase(a.app.settings.replay_dir) ==
                  os.path.normcase(rdir), a.app.settings.replay_dir_status())
        login(ctx, a)
        login(ctx, b)
        ui = a.tab.casual
        ui.refresh()
        ui.set_var.set(_t("FT{wins}", wins=2))
        ui.on_set_change()
        # the input delay box left of Challenge (tk_challenges): 5 frames, as a player picks it with B selected
        ctx.wait(lambda: a.tab.tv_players.exists(b.client.me["id"]), 15, "B in A's player list")
        a.tab.tv_players.selection_set(b.client.me["id"])
        ctx.pump(0.3)
        ch = a.tab.chal
        labels = list(ch.delay_cb.cget("values"))
        ctx.require("A's delay box offers 0-8 for B", "5" in ch.delay_choices(), ch.delay_choices())
        ch.delay_var.set(labels[ch.delay_choices().index("5")])
        ch._delay_chosen()
        ctx.check("A's challenge delay is 5", ch.effective_delay() == "5", ch.effective_delay())
        mid, bar = _casual_challenge(ctx, a, b)
        ctx.check("B's challenge card names FT2", "FT2" in bar, bar)
        ea, mids = _casual_set(ctx, a, b, mid, "FT2 set")
        fight_at = min(a.matches[mids[0]].get("fight_at") or time.time(), b.matches[mids[0]].get("fight_at") or time.time())
        ctx.check("the FT2 set ended with 2 wins for one player", 2 in (ea.get("wins") or []) and
                  ea.get("games") == len(mids), f"{ea.get('wins')} in {ea.get('games')} game(s), {len(mids)} played")
        for p in (a, b):
            got = _game_lines(p, r"rollback loop takes over|lockstep starts")
            ctx.note(f"{p.name}: delay lines: {got[:6]}")
            loops = [ln for ln in got if "takes over" in ln] or got
            ctx.check(f"{p.name}: every game of the set played with input delay 5",
                      loops and all(re.search(r"\(delay 5,|delay 5$", ln) for ln in loops), loops[:4])
        sides = {p.name: _game_lines(p, r"screen side:") for p in (a, b)}
        ctx.note(f"screen side lines: {sides}")
        slot_a = a.matches[mids[0]].get("slot")
        mir_a = any("mirrored" in ln for ln in sides[a.name])
        mir_b = any("mirrored" in ln for ln in sides[b.name])
        # Always right mirrors a P1, Always left a P2
        ctx.check(f"A (P{slot_a + 1}, always right): mirrored exactly when A is P1", mir_a == (slot_a == 0),
                  sides[a.name][-2:])
        ctx.check(f"B (P{2 - slot_a}, always left): mirrored exactly when B is P2", mir_b == (slot_a == 0),
                  sides[b.name][-2:])
    finally:
        sa.close()
        sb.close()
    _cover_checks(ctx, a, sa, fight_at or time.time(), "first boot")
    _cover_checks(ctx, b, sb, fight_at or time.time(), "first boot")
    for p in (a, b):
        leave(ctx, p)
    files = sorted(os.path.join(rdir, n) for n in os.listdir(rdir) if n.endswith(".t5replay"))
    ctx.check("A's replay is in the Unicode folder", len(files) >= 1, os.listdir(rdir))
    ctx.check("... and not in the default folder", not [n for n in os.listdir(os.path.join(a.out, "replays"))
                                                         if n.endswith(".t5replay")]
              if os.path.isdir(os.path.join(a.out, "replays")) else True)
    if files:
        exe = os.path.join(ctx.run.bin, "t5dr.exe")
        exe = exe if os.path.isfile(exe) else ctx.run.exe
        out = os.path.join(ctx.dir, "replay_play")
        from e2e_harness import TOOLS
        r = subprocess.run([sys.executable, os.path.join(TOOLS, "replay_play.py"),
                            "--exe", exe, "--vfs", os.path.join(ctx.run.game_root, "game", "vfs"), "--out", out,
                            "--timeout", "600"] + files, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=900, creationflags=core.CREATE_NO_WINDOW if core.IS_WIN else 0)
        lines = [ln for ln in (r.stdout + r.stderr).splitlines() if re.match(r"\[\d+\] ", ln)]
        ctx.check("the Unicode-folder replay plays back identical to the live set",
                  r.returncode == 0 and lines and all("-- IDENTICAL" in ln for ln in lines),
                  (lines or [(r.stdout + r.stderr)[-300:]])[0][:300])


def _pace_modes(path):
    """pace_mode column of a PS3_FRAMELOG CSV -> {mode: rows}."""
    import csv
    out = {}
    try:
        with open(path, encoding="utf-8", errors="replace", newline="") as f:
            rows = [r for r in csv.reader(f) if r and not r[0].startswith("#")]
    except OSError:
        return out
    if not rows or "pace_mode" not in rows[0]:
        return out
    k = rows[0].index("pace_mode")
    for r in rows[1:]:
        if len(r) > k:
            out[r[k]] = out.get(r[k], 0) + 1
    return out


@scenario("net_vrr_adaptive_120", "15 1.2.0 opt-in", game=True, suites=("game",),
          desc="VRR pacing on one side (A: PS3_VRR_PACING=1, the timer-only mode; mode 2 needs the game window in "
               "front, which a background test never has: it falls back to 0), B default; both with the adaptive "
               "rollback delay (T5_RB_NET_ADAPTIVE_DELAY=1), B also with the experimental practice advantage "
               "comparison switched on (must stay inactive online), RTT 150 / jitter 15 / 2 % loss, Quick match "
               "with input delay Auto: confirmed, 0 mismatching frames, the frame log shows A's pacing mode, the "
               "host logs the jitter delay")
def net_vrr_adaptive_120(ctx):
    if ctx.run.netcode == "lockstep":
        # (review optin-check-120 P2) the harness would add T5_RB_MODE=off to both games, and this scenario
        # checks rollback's adaptive delay; net_vrr_lockstep_120 is the lockstep case
        raise Skip("the rollback case (this run is --netcode lockstep; net_vrr_lockstep_120 covers it)")
    _net_vrr_120(ctx, "rollback", os.environ.get("E2E_VRR_PACING", "1"))


@scenario("net_vrr_lockstep_120", "15 1.2.0 opt-in", game=True, suites=("game",),
          desc="the same in lockstep (both T5_RB_MODE=off): A VRR pacing 1, B default + the practice advantage "
               "comparison on, RTT 150 / jitter 15 / 2 % loss: confirmed, 0 mismatching frames")
def net_vrr_lockstep_120(ctx):
    _net_vrr_120(ctx, "lockstep", os.environ.get("E2E_VRR_PACING", "1"))


VRR_LOSS_PCT = 2.0      # the scenarios' "2 % loss"


def _net_vrr_120(ctx, mode, pacing):
    game_server(ctx)
    fl = os.path.join(ctx.dir, "frames_A.csv")
    tl = os.path.join(ctx.dir, "training_B.log")
    extra = {"T5_RB_MODE": "off"} if mode == "lockstep" else {"T5_RB_NET_ADAPTIVE_DELAY": "1"}
    # mode 2 (controlled present) also wants tearing and no display lock (docs/VRR_PACING_1.2.0.md)
    a = ctx.player("E2E Vrr", char="jin", env=dict(extra, PS3_VRR_PACING=pacing, RSX_PRESENT_MODE="tearing",
                                                   PS3_DISPLAY_LOCK="0", PS3_FRAMELOG=fl))
    b = ctx.player("E2E Fix", char="paul", env=dict(extra, T5_TRAINING="frames", T5_TRAINING_ADV_COMPARE="1",
                                                    T5_TRAINING_LOG=tl))
    login(ctx, a)
    login(ctx, b)
    # loss in percent, as net_case / the proxy take it (review optin-check-120 P2: 0.02 was 0.02 %, not 2 %)
    row = net_case(ctx, a, b, f"VRR {pacing} vs default ({mode}), RTT 150 jitter 15", 150, 15, VRR_LOSS_PCT, "auto", False,
                   None, mode=mode)
    modes = _pace_modes(fl)
    if pacing == "2":
        # controlled present only for a visible window in front (rsx_live_draw_pace_mode): a background game runs
        # the old path; the check is then that it stayed there for the whole match and in sync
        ctx.check("A's frame log: pacing mode 2 in front, else the old path (0) throughout",
                  set(modes) <= {"0", "2"} and sum(modes.values()) > 600, modes)
        ctx.note(f"A's pacing modes (the window was {'in front' if modes.get('2') else 'in the background'}): {modes}")
    else:
        ctx.check(f"A's frame log: pacing mode {pacing} took effect", modes.get(pacing, 0) > 600, modes)
    try:
        with open(tl, encoding="utf-8", errors="replace") as f:
            adv = [ln for ln in f if " adv_compare " in ln]
    except OSError:
        adv = []
    ctx.check("B: the practice advantage comparison stayed inactive online (no adv_compare line)", not adv, adv[:2])
    if mode == "rollback":
        for p in (a, b):
            ctx.note(f"{p.name}: {(_game_lines(p, r'jitter delay:|rollback input delay for this match') or ['-'])[-2:]}")
        host = a if a.matches[list(a.matches)[-1]].get("slot") == 0 else b
        jit = _game_lines(host, r"jitter delay:")
        ctx.check("the host logs the adaptive (jitter) delay, fixed for the match", bool(jit), jit[-1:] or "no line")
    from e2e_harness import TOOLS
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "perf_compare.py"), "pacing", fl], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=120)
    ctx.note(f"perf_compare pacing (A, mode {pacing}): {(r.stdout or r.stderr)[:1500]}")
    with open(os.path.join(ctx.dir, f"pacing_A_mode{pacing}_{mode}.json"), "w", encoding="utf-8") as f:
        f.write(r.stdout or r.stderr)


# ============================================================================== 5b. the rematch question in the game
import e2e_ingame  # noqa: E402

for _name, _desc in (
        ("ingame_rematch_flow", "1.2.0: after a quick match both games ask 'Rematch?' (10 s countdown, the opponent's "
                                "choice); both press Cross in the game -> the rematch in the running session; then Cross "
                                "/ Circle -> no rematch, back to the lobby; the launcher stays behind while asked"),
        ("ingame_rematch_timing", "1.2.0: a yes pressed at 9.2 s still starts the rematch; then nobody answers: the "
                                  "countdown runs out, both back to the lobby"),
        ("ingame_rematch_mash", "1.2.0: both players mash buttons from the KO through the question (3 matches): both "
                                "PCs agree on the rematch, one vote each at most, in sync"),
        ("ingame_rematch_room", "1.2.0: a classic room's match: the in-game rematch stays in the room; a Circle keeps "
                                "both in the room"),
        ("ingame_rematch_relay", "1.2.0: a relayed match's in-game rematch: a new connection, relay again"),
        ("ingame_rematch_off", "1.2.0: one launcher with T5_INGAME_REMATCH=0: no question in the games, the launcher's "
                               "Rematch buttons as before")):
    scenario(_name, "5 rematch", game=True, suites=("game", "ingame"), desc=_desc)(getattr(e2e_ingame, _name))
scenario("ingame_rematch_pictures", "5 rematch", game=True, suites=("ingame_pics",),
         desc="1.2.0: pictures of the in-game question (Lowest in 1280x720, 4K in 1920x1080; every language)")(
    e2e_ingame.ingame_rematch_pictures)


# ============================================================================== 16. Play by IP (1.2.5)
# The Online tab's Play by IP window (tk_direct -> direct_play -> direct_session + MatchDriver), no lobby server:
# one player hosts on a free local port pair (T5_DIRECT_TCP / T5_DIRECT_UDP), the other types 127.0.0.1:<tcp>.
# Router port forwards are off for every e2e player (router_ports False, T5_PORTMAP=0, PortMapper guarded).
DIRECT_ENV_PORTS = ("T5_DIRECT_TCP", "T5_DIRECT_UDP")
# DESIGN_P1 section 5: what may differ between the two PCs' game environments (besides file and folder paths)
DIRECT_MAY_DIFFER = {"T5_NET_MODE", "T5_NET_PORT", "T5_NET_PEER", "T5_NET_RESULT_FILE", "T5_ALWAYS_LEFT",
                     "T5_SCREEN_SIDE", "T5_CTL_DIR", "T5_UI_GENERATION",
                     "T5_NET_TEST_INBOUND",     # (a test hook: the emulated firewall of one PC)
                     # each PC's own files and folders
                     "T5_FIGHT_FILE", "T5_DF_STATUS_FILE", "T5_UI_DIR", "T5_NET_SCRIPT", "T5_NET_PADFILE"}
DIRECT_MUST_HAVE = ("T5_FIGHT", "PS3_FIXED_TIME", "T5_RB_NET_DELAY", "T5_NET_KEY", "T5_NET_SEED", "T5_NET_DELAY",
                    "T5_NET_ROUNDS", "T5_NET_CASUAL", "T5_NET_UNLOCKS", "T5_HUD_NAMES")


def _direct_must_equal(k):
    """DESIGN_P1 section 5: every T5_NET_* but the four per-PC keys (and per-PC paths), T5_FIGHT, T5_NET_START,
    PS3_FIXED_TIME, every T5_HUD_*, every T5_AUTO_SKIP_*, T5_RB_NET_DELAY."""
    if k in DIRECT_MAY_DIFFER:
        return False
    return k.startswith(("T5_NET_", "T5_HUD_", "T5_AUTO_SKIP_")) or k in ("T5_FIGHT", "PS3_FIXED_TIME",
                                                                          "T5_RB_NET_DELAY")


def _is_path(v):
    v = str(v or "")
    return os.path.isabs(v) or "\\" in v or "/" in v


def _direct_env_check(ctx, label, ea, eb, names):
    """One match's two game environments (host ea, joiner eb) by DESIGN_P1 section 5."""
    if not ea or not eb:
        ctx.check(f"{label}: both games' environments recorded", False, f"{len(ea or {})} / {len(eb or {})} keys")
        return
    missing = [k for k in DIRECT_MUST_HAVE if k not in ea or k not in eb]
    ctx.check(f"{label}: both environments carry the session keys", not missing, missing)
    unequal = {k: (ea.get(k), eb.get(k)) for k in sorted(set(ea) | set(eb))
               if _direct_must_equal(k) and ea.get(k) != eb.get(k)}
    ctx.check(f"{label}: every key that must be equal is equal on both PCs (DESIGN 5)", not unequal, unequal)
    other = {k: (ea.get(k), eb.get(k)) for k in sorted(set(ea) | set(eb))
             if not _direct_must_equal(k) and k not in DIRECT_MAY_DIFFER and ea.get(k) != eb.get(k)
             and not (_is_path(ea.get(k)) or _is_path(eb.get(k)))}
    ctx.check(f"{label}: no other key differs (only ports, peer, paths, picture settings)", not other, other)
    ctx.check(f"{label}: the host's game hosts, the joiner's joins",
              (ea.get("T5_NET_MODE"), eb.get("T5_NET_MODE")) == ("host", "join"),
              f"{ea.get('T5_NET_MODE')} / {eb.get('T5_NET_MODE')}")
    ctx.note(f"{label}: env {names[0]} vs {names[1]}: {sum(1 for k in ea if _direct_must_equal(k))} keys equal, "
             f"fight {ea.get('T5_FIGHT')!r}, delay {ea.get('T5_NET_DELAY')}/{ea.get('T5_RB_NET_DELAY')}")


def _stub_env_lines(path):
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for ln in f:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def _btn_on(b):
    try:
        return b.instate(["!disabled"])
    except Exception:        # noqa: BLE001
        return False


def _direct_status(w):
    play = getattr(w, "play", None)
    st = getattr(play, "status", None)
    return st[0] if isinstance(st, tuple) and st else None


def _direct_result_checks(ctx, label, mid, a, b, wa, wb, real):
    """One finished Play by IP match: the same result on both windows and both games."""
    ma, mb = a.matches.get(mid, {}), b.matches.get(mid, {})
    if real:
        match_row(ctx, mid, (a, b), "confirmed", label)
    else:
        ctx.check(f"{label}: confirmed on both PCs", ma.get("status") == "confirmed" and mb.get("status") == "confirmed",
                  f"{ma.get('status')} ({ma.get('reason')}) / {mb.get('status')} ({mb.get('reason')})")
        ra, rb = a.result_file(mid) or {}, b.result_file(mid) or {}
        ctx.check(f"{label}: both games wrote this match's result", ra.get("match") == mid and rb.get("match") == mid,
                  f"{ra.get('match')} / {rb.get('match')}")
        ctx.check(f"{label}: the same winner, score and state hash in both result files",
                  ra.get("winner") == rb.get("winner") and ra.get("score") == rb.get("score") and
                  ra.get("hash") == rb.get("hash"),
                  f"winner {ra.get('winner')}/{rb.get('winner')}, score {ra.get('score')}/{rb.get('score')}")
        ctx.check(f"{label}: 0 mismatching frames", not ra.get("desync") and not rb.get("desync"),
                  f"{ra.get('desync')}/{rb.get('desync')}")
        ctx.check(f"{label}: the session's winner is the games' winner", ma.get("winner") == ra.get("winner"),
                  f"{ma.get('winner')} / {ra.get('winner')}")
    ctx.check(f"{label}: both PCs saw the same winner and score", ma.get("winner") == mb.get("winner") and
              ma.get("score") == mb.get("score"), f"{ma.get('winner')} {ma.get('score')} / {mb.get('winner')} "
                                                  f"{mb.get('score')}")
    w = ma.get("winner")
    want = ("result_won", "result_lost") if w == 0 else ("result_lost", "result_won") if w == 1 else \
        ("result_draw", "result_draw")
    got = (_direct_status(wa), _direct_status(wb))
    ctx.check(f"{label}: the windows say it (host {want[0]}, joiner {want[1]})", got == want, f"{got}")
    ia, ib = (wa.play.info if wa.play else {}), (wb.play.info if wb.play else {})
    ctx.check(f"{label}: the same outcome in both windows", ia.get("outcome") == ib.get("outcome") == "confirmed" and
              ia.get("winner") == ib.get("winner") and ia.get("score") == ib.get("score"),
              f"{ia.get('outcome')} {ia.get('winner')} {ia.get('score')} / {ib.get('outcome')} {ib.get('winner')} "
              f"{ib.get('score')}")


def _direct_flow(ctx, a, b, real):
    """a hosts, b joins: match, results, Play again once (the continued match), b leaves. Returns the match ids."""
    import e2e_harness as harness
    from t5lobby import direct_link
    tcp, udp = harness.free_port(), harness.free_port(socket.SOCK_DGRAM)
    saved = {k: os.environ.get(k) for k in DIRECT_ENV_PORTS}
    os.environ["T5_DIRECT_TCP"], os.environ["T5_DIRECT_UDP"] = str(tcp), str(udp)
    match_s = MATCH_SECONDS_REAL if real else STUB_MATCH_SECONDS
    mids = []
    try:
        wa, wb = a.direct(), b.direct()
        ctx.check("both Play by IP windows open (the Online tab's button)", wa.alive() and wb.alive())
        since = time.time()
        wa.host_button.invoke()
        ctx.wait(lambda: wa.play is not None and wa.play.busy and wa.play.info.get("tcp") == tcp, 10,
                 f"{a.name} hosts on TCP {tcp} / UDP {udp}")
        play_a = wa.play
        wb.addr_var.set(f"127.0.0.1:{tcp}")
        wb.join_button.invoke()
        play_b = wb.play
        ok = ctx.wait(lambda: a.events_of("match_start", since) and b.events_of("match_start", since), 60,
                      "the match starts on both PCs")
        if not ok:
            for p, w in ((a, wa), (b, wb)):
                ctx.note(f"{p.name}: window {_direct_status(w)} {getattr(w.play, 'state', None)} "
                         f"{getattr(w.play, 'info', None)}")
            raise Abort("no match_start")
        sa, sb = a.events_of("match_start", since)[-1], b.events_of("match_start", since)[-1]
        mid = sa.get("match")
        ctx.check("one match id, host P1 / joiner P2, path direct",
                  mid and sb.get("match") == mid and (sa.get("role"), sa.get("slot"), sb.get("role"), sb.get("slot")) ==
                  ("host", 0, "join", 1) and sa.get("path") == sb.get("path") == "direct",
                  f"{mid}/{sb.get('match')} {sa.get('role')}{sa.get('slot')} {sb.get('role')}{sb.get('slot')} "
                  f"{sa.get('path')}")
        ctx.check("the listener stopped at the match start (nothing on the host's TCP port)",
                  ctx.wait(lambda: _tcp_refused(tcp), 5, fail=False), tcp)
        ctx.note(f"match 1 {mid}: fight {sa.get('fight')}, rtt {sa.get('rtt_ms')} ms, delay {sa.get('delay')}, "
                 f"input delay {sa.get('input_delay')}")
        mids.append(mid)
        if real and not wait_fight(ctx, mid, (a, b), timeout=300):
            raise Abort("no FIGHT START in match 1")
        if not wait_results(ctx, mid, (a, b), timeout=match_s):
            raise Abort("no result of match 1")
        ctx.wait(lambda: _direct_status(wa) in ("result_won", "result_lost", "result_draw") and
                 _direct_status(wb) in ("result_won", "result_lost", "result_draw"), 15, "match 1: both windows show the result")
        _direct_result_checks(ctx, "match 1", mid, a, b, wa, wb, real)
        # Play again: the host first, then the joiner (the window's button, as a player)
        ctx.wait(lambda: _btn_on(wa.again_button), 20, f"{a.name}: Play again enabled")
        since2 = time.time()
        wa.again_button.invoke()
        ctx.wait(lambda: _btn_on(wb.again_button) and _direct_status(wb) == "again_offer", 20,
                 f"{b.name}: the window offers Play again")
        wb.again_button.invoke()
        ok = ctx.wait(lambda: a.events_of("match_start", since2) and b.events_of("match_start", since2), 60,
                      "Play again: the next match starts on both PCs")
        if not ok:
            raise Abort("Play again did not start")
        sa2, sb2 = a.events_of("match_start", since2)[-1], b.events_of("match_start", since2)[-1]
        mid2 = sa2.get("match")
        ctx.check("Play again: a new match id, continued in the same session on both PCs",
                  mid2 and mid2 != mid and sb2.get("match") == mid2 and sa2.get("continue") and sb2.get("continue"),
                  f"{mid2}/{sb2.get('match')} continue {sa2.get('continue')}/{sb2.get('continue')}")
        mids.append(mid2)
        if real and not wait_fight(ctx, mid2, (a, b), timeout=300):
            raise Abort("no FIGHT START in match 2")
        if not wait_results(ctx, mid2, (a, b), timeout=match_s):
            raise Abort("no result of match 2")
        ctx.wait(lambda: _direct_status(wa) in ("result_won", "result_lost", "result_draw") and
                 _direct_status(wb) in ("result_won", "result_lost", "result_draw"), 15, "match 2: both windows show the result")
        _direct_result_checks(ctx, "match 2", mid2, a, b, wa, wb, real)
        ctx.check("one game process per PC for both matches", len(a.games) == 1 and len(b.games) == 1,
                  f"{len(a.games)} / {len(b.games)}")
        # the joiner leaves
        ctx.wait(lambda: _btn_on(wb.leave_button), 10, f"{b.name}: Leave enabled")
        wb.leave_button.invoke()
        ctx.wait(lambda: play_a.state == "ended" and play_b.state == "ended", 30, "Leave: both sessions end")
        ctx.check("the host's window says the opponent left, the joiner's that it left",
                  (play_a.info.get("ended"), play_b.info.get("ended")) == ("left", "left_me"),
                  f"{play_a.info.get('ended')} / {play_b.info.get('ended')}")
        ctx.wait(lambda: not any(g.running() for g in a.games + b.games), 20, "both games stopped after the session")
        ctx.check(f"{b.name}'s launcher remembers the host's address",
                  str(b.tab.cfg.get("direct_last") or "").startswith("127.0.0.1"), b.tab.cfg.get("direct_last"))
        wa.close()
        wb.close()
        ctx.check("closed windows: nothing listens on the host's TCP port, its UDP port is free",
                  _tcp_refused(tcp) and direct_link.udp_free(udp), f"tcp {tcp}, udp {udp}")
        ctx.check("the windows are gone from the tab", a.tab.direct is None and b.tab.direct is None)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return mids


MATCH_SECONDS_REAL = 420


def _tcp_refused(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.0)
    try:
        s.connect(("127.0.0.1", int(port)))
        return False
    except OSError:
        return True
    finally:
        s.close()


@scenario("direct_ip", "16 play by ip", suites=("quick", "lobby"),
          desc="1.2.5 Play by IP with stub games, no lobby server: Host, Join 127.0.0.1:<port>, match, the same result "
               "in both windows and games, Play again once (same session, same game), Leave; both games' environments "
               "equal on DESIGN 5's list")
def direct_ip(ctx):
    a = ctx.player("E2E DipHost", kind="stub", char="jin")
    b = ctx.player("E2E DipJoin", kind="stub", char="lili")
    logs = {}
    for p in (a, b):
        logs[p.name] = os.path.join(p.dir, "stub_env.jsonl")
        p.app.settings["extra_env"] = p.app.settings["extra_env"] + f"\nT5_STUB_ENV_LOG={logs[p.name]}"
        p.app.settings.save()
    mids = _direct_flow(ctx, a, b, real=False)
    for k, mid in enumerate(mids, 1):
        _direct_env_check(ctx, f"match {k} (driver env)", a.match_envs.get(mid), b.match_envs.get(mid),
                          (a.name, b.name))
    la, lb = _stub_env_lines(logs[a.name]), _stub_env_lines(logs[b.name])
    ctx.check("each stub game logged one environment per match", len(la) == len(mids) and len(lb) == len(mids),
              f"{len(la)} / {len(lb)} lines, {len(mids)} matches")
    for k, (xa, xb) in enumerate(zip(la, lb), 1):
        ctx.check(f"match {k}: both stub games fought the same match", xa.get("match") == xb.get("match") ==
                  (mids[k - 1] if k <= len(mids) else None), f"{xa.get('match')} / {xb.get('match')}")
        _direct_env_check(ctx, f"match {k} (the stub game's environment)", xa.get("env"), xb.get("env"),
                          (a.name, b.name))


@scenario("direct_ip_game", "16 play by ip", game=True, suites=("game",),
          desc="1.2.5 Play by IP with two real games: Host, Join, in-game picks (Kazuya / Lili, different saves with "
               "custom costumes), match, Play again once, Leave: 0 mismatching frames, equal hashes, same result in "
               "both windows")
def direct_ip_game(ctx):
    # different saves on purpose (DESIGN 5 / gate G3): E2E_COSTUME_A / E2E_COSTUME_B as for int_fw_costumes
    sa, sb = os.environ.get("E2E_COSTUME_A") or "", os.environ.get("E2E_COSTUME_B") or ""
    env_a, env_b = ({"T5_COSTUME_SAVE": sa} if os.path.isfile(sa) else {}), ({"T5_COSTUME_SAVE": sb}
                                                                            if os.path.isfile(sb) else {})
    if not env_a or not env_b:
        ctx.note("no costume saves (E2E_COSTUME_A / E2E_COSTUME_B): both play with default costumes")
    a = ctx.player("E2E DigHost", char="kazuya", env=env_a)
    b = ctx.player("E2E DigJoin", char="lili", env=env_b)
    # E2E_DIRECT_JOIN_GAME_FW=stateful|block: Windows Firewall emulated on the joiner's game only (P1-T10)
    fw = os.environ.get("E2E_DIRECT_JOIN_GAME_FW") or ""
    if fw in ("stateful", "block"):
        b.set_firewall(game=fw)
        ctx.note(f"the joiner's game runs behind an emulated firewall: T5_NET_TEST_INBOUND={fw}")
    mids = _direct_flow(ctx, a, b, real=True)
    for k, mid in enumerate(mids, 1):
        _direct_env_check(ctx, f"match {k}", a.match_envs.get(mid), b.match_envs.get(mid), (a.name, b.name))
        if fw in ("stateful", "block"):
            ctx.check(f"match {k}: the joiner's game got T5_NET_TEST_INBOUND={fw}, the host's none",
                      (b.match_envs.get(mid) or {}).get("T5_NET_TEST_INBOUND") == fw and
                      "T5_NET_TEST_INBOUND" not in (a.match_envs.get(mid) or {}),
                      f"{(b.match_envs.get(mid) or {}).get('T5_NET_TEST_INBOUND')}")
    for k, mid in enumerate(mids, 1):
        f = (a.matches.get(mid) or {}).get("fight") or {}
        ctx.check(f"match {k}: picked in the game (fight.pick)", bool(f.get("pick")), f)
    if env_a and env_b:
        _costume_checks(ctx, "Play by IP", a, b, n_matches=len(mids))


# ------------------------------------------------------------------ Play by IP: the cases around a match (P1-T10)
def _direct_port_env():
    """Free TCP / UDP ports for one hosting into T5_DIRECT_TCP / T5_DIRECT_UDP (read when a window makes its
    controller at Host / Join); returns (tcp, udp, restore)."""
    import e2e_harness as harness
    tcp, udp = harness.free_port(), harness.free_port(socket.SOCK_DGRAM)
    saved = {k: os.environ.get(k) for k in DIRECT_ENV_PORTS}
    os.environ["T5_DIRECT_TCP"], os.environ["T5_DIRECT_UDP"] = str(tcp), str(udp)

    def restore():
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return tcp, udp, restore


def _direct_shows(w, key, params=None):
    """The window's status line is the sentence of `key` (in the launcher's language), and its controller's key."""
    from t5lobby import tk_direct
    try:
        text = w.status_var.get()
    except Exception:          # noqa: BLE001
        return False
    st = getattr(w.play, "status", None) if w.play is not None else None
    if not isinstance(st, tuple) or st[0] != key:
        return False
    want = tk_direct.status_text(key, params if params is not None else st[1],
                                 w._peer_fallback(getattr(w.play, "info", None)))
    return text == want


def _direct_state(w):
    play = getattr(w, "play", None)
    return getattr(play, "state", None)


def _direct_ended(ctx, w, reason, what, timeout=30, name=None):
    """The window's session ended with `reason`; with `name`, its sentence also names that player (left, closed)."""
    ok = ctx.wait(lambda: _direct_state(w) == "ended" and (w.play.info.get("ended") == reason), timeout, fail=False)
    st = getattr(w.play, "status", None) if w.play is not None else None
    ctx.check(what, ok, f"state {_direct_state(w)}, ended {(w.play.info if w.play else {}).get('ended')}, "
                        f"status {st}")
    if ok and name is not None:
        from t5lobby import tk_direct
        want = tk_direct.status_text(reason, {"name": name})
        ctx.check(f"{what}: the sentence names {name}", w.status_var.get() == want,
                  f"{w.status_var.get()!r} (wanted {want!r})")
    return ok


def _games_stopped(ctx, players, what, timeout=20):
    return ctx.wait(lambda: not any(g.running() for p in players for g in p.games), timeout, what)


class _Stranger:
    """A program that is not the friend's launcher, on its own loopback address (127.0.0.x, so the host's limits and
    its bar never touch the friend at 127.0.0.1). Runs in its own thread: the runner keeps pumping Tk meanwhile."""

    def __init__(self, src_ip, port):
        import threading
        self.src_ip, self.port = src_ip, int(port)
        self.answers = []                 # per connection: the message types (refuse:<reason>) the host sent
        self.socks = []                   # silent connections kept open
        self.error = None
        self.busy = 0                     # refuse busy answers tried again (not counted as hellos)
        self._threading = threading
        self._time = time
        self.thread = None

    def _sock(self, timeout=20.0):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.bind((self.src_ip, 0))
        s.settimeout(timeout)
        s.connect(("127.0.0.1", self.port))
        return s

    def garbage(self, data):
        """One connection that sends `data` and stays open (the host must drop it)."""
        s = self._sock()
        s.sendall(data)
        self.socks.append(s)

    def silent(self, n=1):
        for _ in range(n):
            self.socks.append(self._sock())

    def loop_hellos(self, build, loops, udp_answer):
        """`loops` valid hellos with our version and build that never open UDP: udp_answer[i] False = it says its UDP
        failed, None = it says nothing more after `open` (the host's own timeout)."""
        from t5lobby import direct_match as dm

        def run():
            try:
                i = busy = 0
                while i < loops:
                    s = self._sock(timeout=40.0)
                    got = []
                    try:
                        s.sendall(dm.encode(dm.hello(build, "Eve", "jin", [])))
                        reader = dm.LineReader()
                        done = False
                        while not done:
                            data = s.recv(4096)
                            if not data:
                                break
                            for m in reader.feed(data):
                                kind = m.get("t")
                                got.append(f"refuse:{m.get('reason')}" if kind == "refuse" else kind)
                                if kind == "open" and udp_answer[i % len(udp_answer)] is False:
                                    s.sendall(dm.encode(dm.udp_msg(False)))
                                if kind == "refuse":
                                    done = True
                    except (OSError, ValueError) as e:
                        got.append(f"error:{type(e).__name__}")
                    finally:
                        s.close()
                    if got == ["refuse:busy"] and busy < 20:    # the host still ends the last opening: again (as a
                        busy += 1                              # joiner does), not counted as a hello
                        self.busy += 1
                        self._time.sleep(0.5)
                        continue
                    self.answers.append(got)
                    i += 1
            except Exception as e:     # noqa: BLE001
                self.error = repr(e)
        self.thread = self._threading.Thread(target=run, name="e2e-stranger", daemon=True)
        self.thread.start()

    def done(self):
        return self.thread is None or not self.thread.is_alive()

    def close(self):
        for s in self.socks:
            try:
                s.close()
            except OSError:
                pass
        self.socks = []


@scenario("direct_ip_cases", "16 play by ip", suites=("quick", "lobby"),
          desc="1.2.5 Play by IP with stub games, everything around a match: strangers first (garbage, silence, a "
               "looping valid hello without UDP: barred), then the friend gets in (double-clicked Join); Stop hosting "
               "frees the port, a Join then cannot reach it; a dead address; double-clicked Host; another build; the "
               "joiner's game closed; the window closed while hosting and while playing; Join refused while logged "
               "in and while a game runs")
def direct_ip_cases(ctx):
    from t5lobby import direct_link
    from t5lobby.i18n import t as tr
    stub_server(ctx)                      # (only for the "logged in" guard: the Play by IP matches use no server)
    h = ctx.player("E2E DicHost", kind="stub", char="jin")
    j = ctx.player("E2E DicJoin", kind="stub", char="lili")
    wh, wj = h.direct(), j.direct()
    ctx.check("both Play by IP windows open", wh.alive() and wj.alive())
    build = h.tab._build_info()[0].build_id

    # 1. strangers first, then the friend
    tcp, udp, restore = _direct_port_env()
    strangers = []
    try:
        wh.host_button.invoke()
        ctx.wait(lambda: _direct_state(wh) == "hosting" and wh.play.info.get("tcp") == tcp, 10,
                 f"1: {h.name} hosts on TCP {tcp}")
        junk = _Stranger("127.0.0.3", tcp)
        strangers.append(junk)
        junk.garbage(b"GET / HTTP/1.0\r\n\r\n")
        junk.garbage(b"\x00\xff" * 8 + b"\n")
        junk.garbage(b"{" * 3000)                                    # a line far over the limit, never finished
        junk.garbage(b'{"t":"hello","v":1e999}\n')
        junk.garbage(b'{"t":"hello","proto":"t5dr-direct","v":2,"build":"x","name":"N","char":"jin","caps":[],'
                     b'"char":"law"}\n')                            # a duplicate key
        quiet = _Stranger("127.0.0.4", tcp)
        strangers.append(quiet)
        quiet.silent(2)                                              # open, say nothing (the 5 s hello deadline)
        ctx.wait(lambda: (wh.play.info.get("strangers") or 0) >= 5, 20,
                 "1: garbage and silence turned away and counted (strangers)")
        ctx.check("1: still hosting, the listener still accepts", _direct_state(wh) == "hosting" and
                  not _tcp_refused(tcp), f"{_direct_state(wh)} {wh.play.status}")
        n0 = wh.play.info.get("strangers") or 0
        ctx.check("1: the window shows the count of turned-away connections",
                  wh.strangers_var.get() == tr("Other connections turned away: {count}", count=n0),
                  wh.strangers_var.get())
        quiet2 = _Stranger("127.0.0.4", tcp)
        strangers.append(quiet2)
        quiet2.silent(2)                                            # still open while the friend comes in
        eve = _Stranger("127.0.0.2", tcp)
        strangers.append(eve)
        eve.loop_hellos(build, 3, [None, False])
        ctx.wait(eve.done, 60, "1: the looping stranger is done (3 hellos)")
        ctx.note(f"1: what the host answered the looping stranger: {eve.answers} (busy, tried again: {eve.busy}) "
                 f"{eve.error or ''}")
        a = eve.answers
        ctx.check("1: valid hellos without UDP: welcome + open, then refuse udp, twice",
                  len(a) == 3 and all(x[:2] == ["welcome", "open"] and x[-1] == "refuse:udp" for x in a[:2]), a)
        ctx.check("1: the third hello from that address: refuse later (barred), counted",
                  len(a) == 3 and a[2] == ["refuse:later"] and (wh.play.info.get("strangers") or 0) > n0,
                  f"{a[2] if len(a) == 3 else None}, strangers {n0} -> {wh.play.info.get('strangers')}")
        ctx.check("1: no game was started for a stranger", not h.games, len(h.games))
        ctx.wait(lambda: _direct_state(wh) == "hosting" and wh.play.status[0] == "host_wait", 10,
                 "1: hosting goes on after the failed openings")
        # the friend: a double-clicked Join (the button twice, the handler once more)
        since = time.time()
        wj.addr_var.set(f"127.0.0.1:{tcp}")
        wj.join_button.invoke()
        play_j = wj.play
        wj.join_button.invoke()
        wj.do_join()
        wh.host_button.invoke()                                      # (Host pressed again on the host: nothing)
        wh.do_host()
        ctx.check("1: double clicks change nothing (one controller each, still busy)",
                  wj.play is play_j and play_j is not None and play_j.busy and wh.play.busy, f"{_direct_state(wj)}")
        ok = ctx.wait(lambda: h.events_of("match_start", since) and j.events_of("match_start", since), 60,
                      "1: the friend gets in: the match starts on both PCs")
        if not ok:
            raise Abort("no match_start for the friend")
        mid = h.events_of("match_start", since)[-1].get("match")
        ctx.check("1: one match, one game per PC", len(h.games) == 1 and len(j.games) == 1 and
                  len(h.events_of("match_start", since)) == 1 and len(j.events_of("match_start", since)) == 1,
                  f"games {len(h.games)}/{len(j.games)}")
        wait_results(ctx, mid, (h, j), timeout=STUB_MATCH_SECONDS)
        ctx.wait(lambda: _direct_status(wh) in ("result_won", "result_lost", "result_draw") and
                 _direct_status(wj) in ("result_won", "result_lost", "result_draw"), 15, "1: both windows show the result")
        _direct_result_checks(ctx, "1: the friend's match", mid, h, j, wh, wj, real=False)
        ctx.wait(lambda: _btn_on(wj.leave_button), 10)
        wj.leave_button.invoke()
        _direct_ended(ctx, wh, "left", "1: Leave: the host's window says the friend left", name=j.name)
        _direct_ended(ctx, wj, "left_me", "1: Leave: the joiner's window says it left")
        _games_stopped(ctx, (h, j), "1: both games stopped after the session")
    finally:
        for s in strangers:
            s.close()
        restore()

    # 2. a double-clicked Host, Stop hosting, then a Join cannot reach it
    tcp, udp, restore = _direct_port_env()
    try:
        wh.host_button.invoke()
        play_h = wh.play
        wh.host_button.invoke()
        wh.do_host()
        ctx.wait(lambda: _direct_state(wh) == "hosting" and wh.play.info.get("tcp") == tcp, 10,
                 f"2: {h.name} hosts again on TCP {tcp}")
        ctx.check("2: a double-clicked Host makes one controller and one listener", wh.play is play_h and
                  not _tcp_refused(tcp), f"{_direct_state(wh)}")
        ctx.check("2: the host's window shows the home network line and the port line",
                  bool(wh.own_addr_var.get()) and bool(wh.ports_var.get()), f"{wh.own_addr_var.get()!r} "
                                                                            f"{wh.ports_var.get()!r}")
        ctx.wait(lambda: _btn_on(wh.stop_button), 5)
        wh.stop_button.invoke()
        ctx.check("2: Stop hosting: hosting stopped", _direct_state(wh) == "ended" and _direct_shows(wh, "stopped"),
                  f"{_direct_state(wh)} {wh.play.status} {wh.status_var.get()!r}")
        ctx.check("2: Stop hosting frees both ports", ctx.wait(lambda: _tcp_refused(tcp) and direct_link.udp_free(udp),
                                                               5, fail=False), f"tcp {tcp}, udp {udp}")
        wj.addr_var.set(f"127.0.0.1:{tcp}")
        wj.join_button.invoke()
        ctx.wait(lambda: _direct_state(wj) == "ended", 30, "2: the Join to the stopped host ends")
        ctx.check("2: the joiner's window says it could not reach the host (with the port)",
                  _direct_shows(wj, "unreachable", {"port": tcp}), f"{wj.play.status} {wj.status_var.get()!r}")
        ctx.check("2: no game started", not any(g.running() for g in h.games + j.games))
    finally:
        restore()

    # 3. a dead address (nothing listens there)
    import e2e_harness as harness
    dead = harness.free_port()
    wj.addr_var.set(f"127.0.0.9:{dead}")
    t0 = time.time()
    wj.join_button.invoke()
    ctx.check("3: joining shows the connecting state first", _direct_state(wj) == "connecting", _direct_state(wj))
    ctx.wait(lambda: _direct_state(wj) == "ended", 30, "3: the Join to a dead address ends")
    ctx.check("3: the window says it could not reach the host", _direct_shows(wj, "unreachable", {"port": dead}),
              f"{wj.play.status} after {time.time() - t0:.1f} s")
    ctx.check("3: Host and Join work again after it", _btn_on(wj.join_button) and _btn_on(wj.host_button))
    for bad, key in (("my.friend.example", "bad_address"), ("::1", "ipv6"), ("0.0.0.0", "bad_address")):
        wj.addr_var.set(bad)
        wj.join_button.invoke()
        ctx.check(f"3: {bad!r} is refused at once ({key})", _direct_state(wj) == "idle" and _direct_shows(wj, key),
                  f"{_direct_state(wj)} {getattr(wj.play, 'status', None)}")

    # 4. another build
    tcp, udp, restore = _direct_port_env()
    orig_build = j.tab._build_info
    try:
        ob = other_build(j)
        j.tab._build_info = lambda: (ob, None)
        wh.host_button.invoke()
        ctx.wait(lambda: _direct_state(wh) == "hosting" and wh.play.info.get("tcp") == tcp, 10, "4: hosting")
        wj.addr_var.set(f"127.0.0.1:{tcp}")
        wj.join_button.invoke()
        ctx.wait(lambda: _direct_state(wj) == "ended", 30, "4: the Join of another build ends")
        ctx.check("4: the joiner's window says both need the same version (build)", _direct_shows(wj, "build"),
                  f"{wj.play.status} {wj.status_var.get()!r}")
        ctx.check("4: the host goes on hosting; another build is no stranger; no game",
                  _direct_state(wh) == "hosting" and (wh.play.info.get("strangers") or 0) == 0 and
                  not any(g.running() for g in h.games + j.games), f"{_direct_state(wh)} {wh.play.info}")
        # the window closed while hosting
        wh.close()
        ctx.check("4: the host's window closed while hosting: both ports free, the window gone from the tab",
                  ctx.wait(lambda: _tcp_refused(tcp) and direct_link.udp_free(udp), 5, fail=False) and
                  h.tab.direct is None, f"tcp {tcp} udp {udp} direct {h.tab.direct}")
    finally:
        j.tab._build_info = orig_build
        restore()

    # 5. the joiner's game is closed by its player (T5_STUB_FAIL=close)
    jc = ctx.player("E2E DicCloser", kind="stub", char="law", env={"T5_STUB_FAIL": "close"})
    tcp, udp, restore = _direct_port_env()
    try:
        wh, wc = h.direct(), jc.direct()
        since = time.time()
        wh.host_button.invoke()
        ctx.wait(lambda: _direct_state(wh) == "hosting", 10, "5: hosting")
        wc.addr_var.set(f"127.0.0.1:{tcp}")
        wc.join_button.invoke()
        ok = ctx.wait(lambda: h.events_of("match_start", since) and jc.events_of("match_start", since), 60,
                      "5: the match starts on both PCs")
        if ok:
            mid = h.events_of("match_start", since)[-1].get("match")
            _direct_ended(ctx, wh, "closed", "5: the host's window says the friend closed the game", name=jc.name)
            ctx.check("5: ... in its words", _direct_shows(wh, "closed"), f"{wh.play.status} {wh.status_var.get()!r}")
            _direct_ended(ctx, wc, "left_me", "5: the closer's window says it left (its own game was closed)")
            ctx.check("5: ... in its words (not 'the game did not start')", _direct_shows(wc, "left_me"),
                      f"{wc.play.status} {wc.status_var.get()!r}")
            ctx.check("5: the match is a forfeit for the closer on both PCs",
                      h.matches.get(mid, {}).get("status") == jc.matches.get(mid, {}).get("status") == "forfeit" and
                      h.matches.get(mid, {}).get("winner") == jc.matches.get(mid, {}).get("winner") == 0,
                      f"{h.matches.get(mid)} / {jc.matches.get(mid)}")
            _games_stopped(ctx, (h, jc), "5: both games stopped")
            ctx.check("5: the host's TCP port is free, its UDP port too",
                      ctx.wait(lambda: _tcp_refused(tcp) and direct_link.udp_free(udp), 10, fail=False),
                      f"tcp {tcp} udp {udp}")
        wh.close()
        wc.close()
    finally:
        restore()

    # 6. a window closed while playing (long matches)
    hl = ctx.player("E2E DicLongHost", kind="stub", char="jin", env={"T5_STUB_SECONDS": "90"})
    jl = ctx.player("E2E DicLongJoin", kind="stub", char="lili", env={"T5_STUB_SECONDS": "90"})
    tcp, udp, restore = _direct_port_env()
    try:
        wa, wb = hl.direct(), jl.direct()
        since = time.time()
        wa.host_button.invoke()
        ctx.wait(lambda: _direct_state(wa) == "hosting", 10, "6: hosting")
        wb.addr_var.set(f"127.0.0.1:{tcp}")
        wb.join_button.invoke()
        ctx.wait(lambda: _direct_state(wa) == "playing" and _direct_state(wb) == "playing" and
                 any(g.running() for g in hl.games) and any(g.running() for g in jl.games), 60,
                 "6: both play (games running)")
        ctx.sleep(3)
        jl.answer_yes_no = False
        wb.request_close()
        ctx.check("6: closing in a match asks first; No keeps the window and the match",
                  wb.alive() and _direct_state(wb) == "playing", _direct_state(wb))
        jl.answer_yes_no = True
        wb.request_close()
        ctx.check("6: Yes closes the joiner's window", not wb.alive() and jl.tab.direct is None)
        _direct_ended(ctx, wa, "left", "6: the host's window says the friend left", name=jl.name)
        ctx.check("6: ... in its words", _direct_shows(wa, "left"), f"{wa.play.status} {wa.status_var.get()!r}")
        _games_stopped(ctx, (hl, jl), "6: both games stopped")
        mid = (hl.events_of("match_start", since) or [(0, {})])[-1].get("match") if \
            hl.events_of("match_start", since) else None
        if mid:
            ctx.check("6: the host's match ends as the friend's forfeit", hl.matches.get(mid, {}).get("status") ==
                      "forfeit" and hl.matches.get(mid, {}).get("winner") == 0, hl.matches.get(mid))
        # and the host closes its window in the next match's hosting... and while playing (the other way round)
        wa.close()
        ctx.check("6: closed windows: ports free", ctx.wait(lambda: _tcp_refused(tcp) and direct_link.udp_free(udp), 5,
                                                            fail=False), f"tcp {tcp} udp {udp}")
    finally:
        restore()
    tcp, udp, restore = _direct_port_env()
    try:
        wa, wb = hl.direct(), jl.direct()
        wa.host_button.invoke()
        ctx.wait(lambda: _direct_state(wa) == "hosting", 10, "6b: hosting again")
        wb.addr_var.set(f"127.0.0.1:{tcp}")
        wb.join_button.invoke()
        ctx.wait(lambda: _direct_state(wa) == "playing" and _direct_state(wb) == "playing" and
                 sum(g.running() for g in hl.games) == 1 and sum(g.running() for g in jl.games) == 1, 60,
                 "6b: both play again (new games)")
        ctx.sleep(3)
        hl.answer_yes_no = True
        wa.request_close()
        ctx.check("6b: the host's window closed while playing", not wa.alive() and hl.tab.direct is None)
        _direct_ended(ctx, wb, "left", "6b: the joiner's window says the host left", name=hl.name)
        _games_stopped(ctx, (hl, jl), "6b: both games stopped")
        ctx.check("6b: the host's ports are free", ctx.wait(lambda: _tcp_refused(tcp) and direct_link.udp_free(udp), 5,
                                                            fail=False), f"tcp {tcp} udp {udp}")
        wb.close()
    finally:
        restore()

    # 7. guards: Join refused while logged in to a lobby, and while a game runs
    g = ctx.player("E2E DicGuard", kind="stub", char="jin")
    wg = g.direct()
    login(ctx, g)
    wg.addr_var.set("127.0.0.1:7810")
    wg.join_button.invoke()
    want = tr("Log out of the lobby first. Play by IP works without a server.")
    ctx.check("7: Join while logged in: refused with its text, nothing started",
              wg.play is None and wg.status_var.get() == want, f"{wg.status_var.get()!r}")
    wg.host_button.invoke()
    ctx.check("7: Host while logged in: refused too", wg.play is None and wg.status_var.get() == want)
    g.logout()
    ctx.wait(lambda: g.tab.client is None, 10, "7: logged out")
    ctl = os.path.join(g.dir, "ctl-offline")
    os.makedirs(ctl, exist_ok=True)
    game = g.app.start_game({"T5_CTL_DIR": ctl})
    ctx.wait(lambda: game is not None and game.running(), 10, "7: an (offline) game runs")
    wg.join_button.invoke()
    want = tr("A game is already running. Close it first.")
    ctx.check("7: Join while a game runs: refused with its text, nothing started",
              wg.play is None and wg.status_var.get() == want, f"{wg.status_var.get()!r}")
    game.stop()
    ctx.wait(lambda: not game.running(), 10, "7: the game closed")
    tcp, udp, restore = _direct_port_env()
    try:
        wg.host_button.invoke()
        ctx.check("7: with the game closed and logged out, Host works", _direct_state(wg) == "hosting",
                  f"{_direct_state(wg)} {getattr(wg.play, 'status', None)}")
        wg.close()
        ctx.check("7: closed: the port is free", ctx.wait(lambda: _tcp_refused(tcp), 5, fail=False), tcp)
    finally:
        restore()
    for p in (h, j, jc, hl, jl, g):
        w = p.tab.direct
        if w is not None:
            w.close()
    _games_stopped(ctx, (h, j, jc, hl, jl, g), "every game of the scenario stopped")


@scenario("direct_ip_fw", "16 play by ip", suites=("quick", "lobby"),
          desc="1.2.5 Play by IP behind an emulated Windows Firewall (stub games): the joiner's launcher socket and "
               "game on 'stateful' (only replies get in): the match starts and both show the same result; control: "
               "the host's launcher on 'stateful': the joiner gets the UDP text, the host goes on hosting")
def direct_ip_fw(ctx):
    from t5lobby import direct_link
    a = ctx.player("E2E DifHost", kind="stub", char="jin")
    b = ctx.player("E2E DifJoin", kind="stub", char="lili")
    b.set_firewall(game="stateful", launcher="stateful")
    tcp, udp, restore = _direct_port_env()
    try:
        wa, wb = a.direct(), b.direct()
        since = time.time()
        wa.host_button.invoke()
        ctx.wait(lambda: _direct_state(wa) == "hosting", 10, "firewalled joiner: hosting")
        wb.addr_var.set(f"127.0.0.1:{tcp}")
        wb.join_button.invoke()
        ok = ctx.wait(lambda: a.events_of("match_start", since) and b.events_of("match_start", since), 60,
                      "firewalled joiner: the match starts on both PCs")
        if not ok:
            for p, w in ((a, wa), (b, wb)):
                ctx.note(f"{p.name}: window {_direct_status(w)} {_direct_state(w)} {getattr(w.play, 'info', None)}")
            raise Abort("no match_start")
        mid = a.events_of("match_start", since)[-1].get("match")
        ctx.check("firewalled joiner: its launcher's UDP opening ran behind the filter",
                  getattr(wb.play, "test_inbound", None) == "stateful", getattr(wb.play, "test_inbound", None))
        ctx.check("firewalled joiner: its game got the filter (T5_NET_TEST_INBOUND=stateful), the host's none",
                  (b.match_envs.get(mid) or {}).get("T5_NET_TEST_INBOUND") == "stateful" and
                  "T5_NET_TEST_INBOUND" not in (a.match_envs.get(mid) or {}),
                  f"{(b.match_envs.get(mid) or {}).get('T5_NET_TEST_INBOUND')}")
        wait_results(ctx, mid, (a, b), timeout=STUB_MATCH_SECONDS)
        ctx.wait(lambda: _direct_status(wa) in ("result_won", "result_lost", "result_draw") and
                 _direct_status(wb) in ("result_won", "result_lost", "result_draw"), 15,
                 "firewalled joiner: both windows show the result")
        _direct_result_checks(ctx, "firewalled joiner", mid, a, b, wa, wb, real=False)
        gl = b.games[-1].log_path if b.games else None
        text = open(gl, encoding="utf-8", errors="replace").read() if gl and os.path.isfile(gl) else ""
        ctx.check("firewalled joiner: its game ran with the filter on (its log says so)",
                  "inbound firewall emulated (stateful)" in text, gl)
        ctx.wait(lambda: _btn_on(wb.leave_button), 10)
        wb.leave_button.invoke()
        _direct_ended(ctx, wa, "left", "firewalled joiner: Leave ends the host's session", name=b.name)
        _games_stopped(ctx, (a, b), "firewalled joiner: both games stopped")
        wa.close()
        wb.close()
    finally:
        restore()

    # control: the host's launcher behind the filter -> its punch socket never hears the joiner
    c = ctx.player("E2E DifFwHost", kind="stub", char="jin")
    d = ctx.player("E2E DifOpenJoin", kind="stub", char="lili")
    c.set_firewall(launcher="stateful")
    tcp, udp, restore = _direct_port_env()
    try:
        wc, wd = c.direct(), d.direct()
        wc.host_button.invoke()
        ctx.wait(lambda: _direct_state(wc) == "hosting", 10, "control: hosting behind the filter")
        wd.addr_var.set(f"127.0.0.1:{tcp}")
        t0 = time.time()
        wd.join_button.invoke()
        ctx.wait(lambda: _direct_state(wd) == "ended", 45, "control: the joiner's attempt ends")
        ctx.check("control: the joiner gets the UDP text (the host must open UDP too)",
                  _direct_shows(wd, "udp"), f"{getattr(wd.play, 'status', None)} {wd.status_var.get()!r} after "
                                            f"{time.time() - t0:.1f} s")
        ctx.wait(lambda: _direct_state(wc) == "hosting" and wc.play.status[0] == "host_wait", 15,
                 "control: the host goes on hosting")
        ctx.check("control: no game started on either PC", not c.games and not d.games, f"{len(c.games)}/{len(d.games)}")
        wc.close()
        wd.close()
        ctx.check("control: closed: the host's ports are free",
                  ctx.wait(lambda: _tcp_refused(tcp) and direct_link.udp_free(udp), 5, fail=False), f"{tcp}/{udp}")
    finally:
        restore()

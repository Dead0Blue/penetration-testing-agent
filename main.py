import argparse
import ipaddress
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress

from pentest_ai.agent import PentestAgent
from pentest_ai.config import load_engagement_config, apply_profile_overrides
from pentest_ai.tools.dir_bruteforce import set_dir_http_delay
from pentest_ai.tools.http_metadata import set_http_delay


VERSION = "0.1.0"

console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Penetration testing AI assistant (for authorized testing only)."
    )
    parser.add_argument(
        "--target",
        action="append",
        help=(
            "Hostname or IP address of the target (must be in authorized scope). "
            "Can be provided multiple times. "
            "Required unless --targets-file is used."
        ),
    )
    parser.add_argument(
        "--targets-file",
        type=Path,
        help="Path to a file with one target per line (ignored if empty lines or '#').",
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Optional engagement YAML config (targets, notes, tools, rate limits, scope).",
    )
    parser.add_argument(
        "--profile",
        choices=["light-recon", "webapp-deep", "internal-scan"],
        help="Engagement profile that controls which tools run by default.",
    )
    parser.add_argument(
        "--notes",
        default="",
        help="Optional engagement notes / scope (e.g. allowed ports, test window).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("report.md"),
        help=(
            "Path to save the generated report (Markdown) for single-target runs. "
            "For multi-target runs, use --output-dir instead."
        ),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("reports"),
        help="Directory to store per-target reports for multi-target runs.",
    )
    parser.add_argument(
        "--sessions-dir",
        type=Path,
        default=Path("sessions"),
        help="Directory to store session history (Markdown, JSON, metadata).",
    )
    parser.add_argument(
        "--no-nmap",
        action="store_true",
        default=None,
        help="Disable nmap integration, even if nmap is installed.",
    )
    parser.add_argument(
        "--no-dir-bruteforce",
        action="store_true",
        default=None,
        help="Disable built-in HTTP directory brute forcing.",
    )
    parser.add_argument(
        "--dir-wordlist",
        type=Path,
        help="Optional custom wordlist file for directory brute forcing.",
    )
    parser.add_argument(
        "--dir-scanner",
        choices=["builtin", "gobuster", "ffuf"],
        default="builtin",
        help=(
            "Directory brute-force backend. "
            "External scanners (gobuster/ffuf) require the corresponding binary on PATH "
            "and a wordlist via --dir-wordlist."
        ),
    )
    parser.add_argument(
        "--http-delay-ms",
        type=int,
        default=0,
        help="Delay in milliseconds between HTTP metadata requests (basic rate limiting).",
    )
    parser.add_argument(
        "--dir-delay-ms",
        type=int,
        default=0,
        help="Delay in milliseconds between directory brute-force requests.",
    )
    parser.add_argument(
        "--allow-private",
        action="store_true",
        help="Allow scanning private or loopback IP ranges (e.g. 10.0.0.0/8, 127.0.0.1).",
    )
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="Show which actions would be taken, but do not run any scans.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="More verbose console output.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Minimal console output (only errors and final locations).",
    )
    parser.add_argument(
        "--model",
        default="",
        help="OpenAI model to use for report generation (default: gpt-4.1-mini, or set via OPENAI_MODEL env var).",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Print version and exit.",
    )
    return parser.parse_args()


def _is_valid_target(target: str) -> bool:
    """
    Validate that a target is a valid hostname or IP address.
    """
    # Check if it's a valid IP address
    try:
        ipaddress.ip_address(target)
        return True
    except ValueError:
        pass
    
    # Check if it's a valid hostname (RFC 1123)
    # Allow: letters, numbers, hyphens, dots; must start/end with alphanumeric
    if len(target) > 253:
        return False
    
    # Hostname pattern: labels separated by dots, each label 1-63 chars
    hostname_pattern = re.compile(
        r'^(?!-)[a-zA-Z0-9-]{1,63}(?<!-)(\.(?!-)[a-zA-Z0-9-]{1,63}(?<!-))*$'
    )
    return bool(hostname_pattern.match(target))


def _load_targets(args: argparse.Namespace) -> List[str]:
    targets: List[str] = []

    # CLI-provided targets
    if args.target:
        targets.extend(args.target)

    # Targets from file
    if args.targets_file and args.targets_file.is_file():
        for line in args.targets_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            targets.append(line)

    # Targets from engagement config
    cfg_targets: List[str] = getattr(args, "_cfg_targets", [])
    targets.extend(cfg_targets)

    unique_targets = sorted(set(targets))
    
    # Validate all targets
    invalid_targets = [t for t in unique_targets if not _is_valid_target(t)]
    if invalid_targets:
        raise SystemExit(f"Invalid target(s): {invalid_targets}. Must be valid hostname or IP address.")
    
    if not unique_targets:
        raise SystemExit(
            "You must provide at least one --target/--targets-file or non-empty config targets."
        )

    # Basic scope guard against private/loopback ranges unless explicitly allowed
    if not args.allow_private:
        filtered: List[str] = []
        blocked: List[str] = []
        for t in unique_targets:
            try:
                ip = ipaddress.ip_address(t)
                if ip.is_private or ip.is_loopback:
                    blocked.append(t)
                    continue
            except ValueError:
                if t in {"localhost"}:
                    blocked.append(t)
                    continue
            filtered.append(t)

        if blocked and not filtered:
            raise SystemExit(
                f"Refusing to scan only private/loopback targets {blocked}. "
                "Pass --allow-private or adjust your config."
            )
        unique_targets = filtered

    return unique_targets


def main() -> None:
    args = parse_args()

    if args.version:
        console.print(f"Penetration Testing AI Agent v{VERSION}")
        return

    # Load engagement config (optional) and apply profile defaults
    cfg = None
    if args.config and args.config.is_file():
        cfg = load_engagement_config(args.config)
        cfg = apply_profile_overrides(cfg, args.profile or cfg.profile)
        # Expose targets for _load_targets
        setattr(args, "_cfg_targets", cfg.targets)
        # Use notes from config if CLI did not set any
        if not args.notes and cfg.notes:
            args.notes = cfg.notes
        # If config specifies tool flags and CLI did not override, honour them
        # CLI override check: if None, user didn't specify the flag
        if cfg.enable_nmap is not None and args.no_nmap is None:
            args.no_nmap = not cfg.enable_nmap
        if cfg.enable_dir_bruteforce is not None and args.no_dir_bruteforce is None:
            args.no_dir_bruteforce = not cfg.enable_dir_bruteforce
        if cfg.dir_scanner and args.dir_scanner == "builtin":
            args.dir_scanner = cfg.dir_scanner
        if cfg.dir_wordlist and not args.dir_wordlist:
            args.dir_wordlist = cfg.dir_wordlist
        if cfg.http_delay_ms and not args.http_delay_ms:
            args.http_delay_ms = cfg.http_delay_ms
        if cfg.dir_delay_ms and not args.dir_delay_ms:
            args.dir_delay_ms = cfg.dir_delay_ms
        if cfg.allow_private:
            args.allow_private = True
        if cfg.model and not args.model:
            args.model = cfg.model

    targets = _load_targets(args)

    # Apply basic rate limiting for HTTP operations
    set_http_delay(args.http_delay_ms / 1000.0)
    set_dir_http_delay(args.dir_delay_ms / 1000.0)

    multi_target = len(targets) > 1
    if multi_target:
        args.output_dir.mkdir(parents=True, exist_ok=True)

    # Session tracking
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    session_root = args.sessions_dir / run_id
    session_root.mkdir(parents=True, exist_ok=True)

    session_meta = {
        "run_id": run_id,
        "engagement_id": f"pentest-{run_id}",
        "targets": targets,
        "notes": args.notes,
        "profile": args.profile or (cfg.profile if cfg else None),
        "config": str(args.config) if args.config else None,
    }

    if args.plan_only:
        console.print(Panel.fit(f"[bold]Plan only:[/bold] would scan targets: {targets}"))
        console.print(
            Panel.fit(
                f"Tools: nmap={'on' if not args.no_nmap else 'off'}, "
                f"dir_bruteforce={'on' if not args.no_dir_bruteforce else 'off'} "
                f"(scanner={args.dir_scanner})",
                title="Planned Tools",
            )
        )
        return

    with Progress(console=console, transient=args.quiet) as progress:
        task = progress.add_task("Recon", total=len(targets))

        for target in targets:
            if not args.quiet:
                console.print(Panel.fit(f"[bold]Starting recon for:[/bold] {target}"))
            agent = PentestAgent(
                target=target,
                scope_notes=args.notes,
                enable_nmap=not args.no_nmap,
                enable_dir_bruteforce=not args.no_dir_bruteforce,
                dir_wordlist=args.dir_wordlist,
                dir_scanner=args.dir_scanner,
                model=args.model or None,
            )

            findings = agent.run_recon()

            if not args.quiet:
                console.print(Panel.fit("[bold]Generating AI analysis report...[/bold]"))
            report = agent.generate_report(findings=findings)

            if multi_target:
                safe_name = target.replace(":", "_").replace("/", "_").replace("\\", "_")
                out_path = args.output_dir / f"{safe_name}.md"
                json_path = args.output_dir / f"{safe_name}.json"
            else:
                out_path = args.output
                json_path = out_path.with_suffix(".json")

            # Write main outputs
            out_path.write_text(report, encoding="utf-8")
            json_payload = agent.serialize_findings(findings)
            # Add metadata to JSON output
            json_payload = {
                "schema_version": "1.0.0",
                "engagement_id": session_meta["engagement_id"],
                "run_id": run_id,
                "target": target,
                "timestamp": run_id,
                "findings": json_payload,
            }
            json_path.write_text(
                json.dumps(
                    json_payload,
                    indent=2,
                    sort_keys=True,
                    default=str,
                ),
                encoding="utf-8",
            )

            # Copy into session folder as well
            safe_name = target.replace(":", "_").replace("/", "_").replace("\\", "_")
            (session_root / f"{safe_name}.md").write_text(report, encoding="utf-8")
            (session_root / f"{safe_name}.json").write_text(
                json.dumps(json_payload, indent=2, sort_keys=True, default=str),
                encoding="utf-8",
            )

            if not args.quiet:
                console.print(
                    Panel.fit(
                        f"[bold green]Report written to[/bold green] {out_path}\n"
                        f"[bold green]Findings JSON written to[/bold green] {json_path}",
                        title=f"Done: {target}",
                    )
                )

            progress.update(task, advance=1)

    # Update sessions index
    index_path = args.sessions_dir / "index.json"
    index: List[dict] = []
    if index_path.is_file():
        try:
            index = json.loads(index_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            index = []
    index.append(session_meta)
    index_path.write_text(json.dumps(index, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()


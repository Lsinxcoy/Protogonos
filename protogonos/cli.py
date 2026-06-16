"""Protogonos CLI — command line interface."""
from __future__ import annotations
import argparse
import asyncio
import logging
import sys
from pathlib import Path


def setup_logging(log_level: str = "INFO"):
    Path("Z:/Protogonos/logs").mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("Z:/Protogonos/logs/protogonos.log"),
        ],
    )


async def run_evolution():
    """Run a single evolution cycle."""
    logger = logging.getLogger("protogonos.cli")
    logger.info("Starting Protogonos evolution system")

    from .core.orchestrator import GoalDrivenOrchestrator
    from .core.goal_manager import GoalPriority

    orchestrator = GoalDrivenOrchestrator()

    # Create default goals
    orchestrator.create_goal(
        name="Performance Optimization",
        target_metrics={"speed": 0.8, "efficiency": 0.7},
        target_layers=[0, 1, 2, 3, 4],
        target_directions=["performance"],
        priority=GoalPriority.HIGH,
    )

    orchestrator.create_goal(
        name="Capability Expansion",
        target_metrics={"features": 0.6, "skills": 0.5},
        target_layers=[5, 6, 7, 8, 9],
        target_directions=["capability"],
        priority=GoalPriority.MEDIUM,
    )

    # Run evolution cycle
    steps = orchestrator.run_evolution_cycle(max_steps=50)
    logger.info(f"Completed {len(steps)} evolution steps")

    # Print status
    status = orchestrator.get_status()
    logger.info(f"System status: {status}")
    return status


async def run_server():
    """Run as API server."""
    try:
        from fastapi import FastAPI
        import uvicorn
        app = FastAPI(title="Protogonos", version="1.0.0")

        @app.get("/health")
        async def health():
            return {"status": "healthy", "version": "1.0.0"}

        @app.get("/status")
        async def status():
            return {"system": "Protogonos", "version": "1.0.0", "status": "running"}

        uvicorn.run(app, host="0.0.0.0", port=8080)
    except ImportError:
        print("FastAPI/uvicorn not installed. Install with: pip install fastapi uvicorn")


def main():
    parser = argparse.ArgumentParser(description="Protogonos — First-Born Evolution System")
    parser.add_argument("--mode", choices=["run", "server", "test"], default="run",
                       help="Operating mode")
    parser.add_argument("--log-level", default="INFO", help="Logging level")
    parser.add_argument("--max-steps", type=int, default=50, help="Max evolution steps")
    args = parser.parse_args()

    setup_logging(args.log_level)

    if args.mode == "run":
        asyncio.run(run_evolution())
    elif args.mode == "server":
        asyncio.run(run_server())
    elif args.mode == "test":
        print("Running tests...")
        import subprocess
        subprocess.run([sys.executable, "-m", "pytest", "tests/", "-v"])


if __name__ == "__main__":
    main()
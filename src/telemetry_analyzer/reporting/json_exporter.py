"""JSON metrics exporter."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


class JSONExporter:
    """Export metrics to JSON format."""

    def export(
        self,
        metrics: Dict[str, Any],
        output_path: Path,
        config: Dict[str, Any] = None
    ) -> Path:
        """Export metrics to JSON file.

        Args:
            metrics: Metrics dictionary to export
            output_path: Output file path
            config: Optional configuration metadata

        Returns:
            Path to exported file
        """
        output = {
            "metadata": {
                "generated_at": datetime.utcnow().isoformat() + "Z",
                "version": "1.0",
                "generator": "telemetry-analyzer",
            },
            "metrics": metrics,
        }

        if config:
            output["config"] = config

        # Ensure parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Write JSON
        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2, default=str)

        return output_path

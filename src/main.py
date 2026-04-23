import sys

from config_loader import load_config
from logger_setup import setup_logger
from orchestrator import run_checks
from report_generator import generate_html_report


def main():
    logger = setup_logger("logs")
    logger.info("AWS Waste Finder - Starting")

    try:
        logger.info("Loading configuration...")
        config = load_config("config.json")
        logger.info("Configuration loaded. Business: %s", config.business_name)

        if config.demo_mode:
            logger.info("Mode: DEMO (no AWS credentials required)")
        else:
            logger.info("Mode: LIVE AWS SCAN")

        logger.info("Running enabled checks...")
        report = run_checks(config)
        logger.info("Checks complete. Total results: %s", len(report.results))
        logger.info(
            "Summary: %s cost savings checks, %s informational checks, total estimated monthly savings $%.2f",
            len(report.cost_savings_results),
            len(report.informational_results),
            report.total_estimated_savings,
        )

        logger.info("Generating HTML report...")
        report_path = generate_html_report(
            report,
            output_folder=config.report.output_folder,
        )

        logger.info("Report generated: %s", report_path)
        logger.info("Startup complete.")
        return 0

    except SystemExit as exc:
        message = str(exc)
        if message:
            logger.error("Configuration error: %s", message)
            print(f"ERROR: {message}")
        else:
            logger.error("Configuration error caused the application to exit.")
            print("ERROR: Configuration error caused the application to exit.")
        return 1

    except Exception as exc:
        logger.exception("Application failed: %s", exc)
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
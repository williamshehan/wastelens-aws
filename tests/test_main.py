from models import AppConfig, AWSConfig, ReportConfig, ScanReport


def make_config():
    return AppConfig(
        demo_mode=True,
        business_name="Demo Company",
        cloud_provider="aws",
        aws=AWSConfig(
            access_key_id="",
            secret_access_key="",
            region="us-east-1",
        ),
        report=ReportConfig(
            format="html",
            output_folder="reports",
        ),
        checks={},
    )


class DummyLogger:
    def info(self, *args, **kwargs):
        pass

    def error(self, *args, **kwargs):
        pass

    def exception(self, *args, **kwargs):
        pass


def test_main_returns_zero_on_success(monkeypatch):
    import main

    config = make_config()
    report = ScanReport(
        business_name="Demo Company",
        region="us-east-1",
        demo_mode=True,
        results=[],
    )

    monkeypatch.setattr(main, "setup_logger", lambda folder: DummyLogger())
    monkeypatch.setattr(main, "load_config", lambda path: config)
    monkeypatch.setattr(main, "run_checks", lambda passed_config: report)
    monkeypatch.setattr(main, "generate_html_report", lambda report, output_folder: "reports\\report_test.html")

    result = main.main()

    assert result == 0


def test_main_returns_one_on_config_system_exit(monkeypatch, capsys):
    import main

    monkeypatch.setattr(main, "setup_logger", lambda folder: DummyLogger())
    monkeypatch.setattr(main, "load_config", lambda path: (_ for _ in ()).throw(SystemExit("Config file is invalid.")))

    result = main.main()
    captured = capsys.readouterr()

    assert result == 1
    assert "ERROR: Config file is invalid." in captured.out


def test_main_returns_one_on_orchestrator_failure(monkeypatch, capsys):
    import main

    config = make_config()

    monkeypatch.setattr(main, "setup_logger", lambda folder: DummyLogger())
    monkeypatch.setattr(main, "load_config", lambda path: config)
    monkeypatch.setattr(main, "run_checks", lambda passed_config: (_ for _ in ()).throw(RuntimeError("Check execution failed.")))

    result = main.main()
    captured = capsys.readouterr()

    assert result == 1
    assert "ERROR: Check execution failed." in captured.out


def test_main_returns_one_on_report_generation_failure(monkeypatch, capsys):
    import main

    config = make_config()
    report = ScanReport(
        business_name="Demo Company",
        region="us-east-1",
        demo_mode=True,
        results=[],
    )

    monkeypatch.setattr(main, "setup_logger", lambda folder: DummyLogger())
    monkeypatch.setattr(main, "load_config", lambda path: config)
    monkeypatch.setattr(main, "run_checks", lambda passed_config: report)
    monkeypatch.setattr(
        main,
        "generate_html_report",
        lambda report, output_folder: (_ for _ in ()).throw(OSError("Could not write report file.")),
    )

    result = main.main()
    captured = capsys.readouterr()

    assert result == 1
    assert "ERROR: Could not write report file." in captured.out
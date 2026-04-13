from analyzer.diff_parser import parse_pull_request, simulate_diff


def test_parse_unified_diff_extracts_files_and_lines() -> None:
    parsed = parse_pull_request(repo_url="https://github.com/example/repo", diff=simulate_diff(), commit_messages=["fix order flow"])

    assert parsed.repo_url == "https://github.com/example/repo"
    assert len(parsed.files) == 1
    assert parsed.files[0].path == "app/orders.py"
    assert parsed.total_added_lines > 10
    assert parsed.total_deleted_lines == 1
    assert parsed.commit_messages == ["fix order flow"]


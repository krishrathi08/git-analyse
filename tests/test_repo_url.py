import pytest

from app.utils.repo_url import parse_github_repo_url


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/owner/repo",
        "https://github.com/owner/repo/",
        "https://github.com/owner/repo.git",
        "https://www.github.com/owner/repo",
        "  https://github.com/owner/repo  ",
        "https://github.com/owner/repo/tree/main/src",
    ],
)
def test_parses_owner_and_repo(url):
    assert parse_github_repo_url(url) == ("owner", "repo")


@pytest.mark.parametrize(
    "url",
    [
        "https://gitlab.com/owner/repo",
        "https://github.com.evil.example/owner/repo",
        "github.com/owner/repo",  # no scheme -> no netloc
        "https://github.com/owner",
        "https://github.com/",
        "https://github.com/owner/.git",
    ],
)
def test_rejects_non_github_or_incomplete_urls(url):
    with pytest.raises(ValueError):
        parse_github_repo_url(url)

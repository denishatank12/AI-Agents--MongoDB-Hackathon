"""GitHub integration for monitoring commits, PRs, and code patterns."""
from github import Github
from github import GithubException
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from config.settings import settings
import asyncio


class GitHubIntegration:
    """GitHub API integration for data ingestion."""
    
    def __init__(self):
        if settings.github_token:
            self.github = Github(settings.github_token)
            self.org = self.github.get_organization(settings.github_org) if settings.github_org else None
        else:
            self.github = None
            self.org = None
    
    async def get_recent_commits(
        self,
        repo_name: Optional[str] = None,
        since: Optional[datetime] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get recent commits from a repository."""
        if not self.github:
            return []
        
        # If no repo_name provided, return empty list with helpful message
        if not repo_name or repo_name == '':
            return []
        
        try:
            repo = None
            # If org is set and repo_name doesn't contain '/', assume it's in the org
            if self.org and '/' not in repo_name:
                try:
                    repo = self.org.get_repo(repo_name)
                except GithubException as e:
                    # If 404 or other error, fallback to direct access
                    if e.status == 404:
                        try:
                            repo = self.github.get_repo(repo_name)
                        except GithubException:
                            # Try with org prefix
                            if settings.github_org:
                                try:
                                    repo = self.github.get_repo(f"{settings.github_org}/{repo_name}")
                                except GithubException:
                                    repo = None
                    else:
                        raise
            
            if not repo:
                # Try as owner/repo format or just repo name
                try:
                    repo = self.github.get_repo(repo_name)
                except GithubException:
                    # Try with org prefix if available
                    if settings.github_org:
                        try:
                            repo = self.github.get_repo(f"{settings.github_org}/{repo_name}")
                        except GithubException:
                            return []
                    else:
                        return []
            
            if not repo:
                return []
            
            commits = repo.get_commits(since=since)
            
            results = []
            for commit in commits[:limit]:
                results.append({
                    "sha": commit.sha,
                    "message": commit.commit.message,
                    "author": commit.commit.author.name,
                    "date": commit.commit.author.date.isoformat(),
                    "url": commit.html_url,
                    "files": [f.filename for f in commit.files],
                    "additions": commit.stats.additions,
                    "deletions": commit.stats.deletions
                })
            
            return results
        except Exception as e:
            print(f"Error fetching commits: {e}")
            return []
    
    async def get_recent_prs(
        self,
        repo_name: str,
        state: str = "all",
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get recent pull requests."""
        if not self.github:
            return []
        
        try:
            # If org is set and repo_name doesn't contain '/', assume it's in the org
            if self.org and '/' not in repo_name:
                repo = self.org.get_repo(repo_name)
            else:
                # Try as owner/repo format or just repo name
                repo = self.github.get_repo(repo_name)
            prs = repo.get_pulls(state=state, sort="updated")
            
            results = []
            for pr in prs[:limit]:
                results.append({
                    "number": pr.number,
                    "title": pr.title,
                    "body": pr.body,
                    "author": pr.user.login,
                    "state": pr.state,
                    "created_at": pr.created_at.isoformat(),
                    "updated_at": pr.updated_at.isoformat(),
                    "merged_at": pr.merged_at.isoformat() if pr.merged_at else None,
                    "url": pr.html_url,
                    "labels": [label.name for label in pr.labels],
                    "review_comments": [c.body for c in pr.get_review_comments()]
                })
            
            return results
        except Exception as e:
            print(f"Error fetching PRs: {e}")
            return []
    
    async def get_code_patterns(
        self,
        repo_name: str,
        file_pattern: str = "*.py"
    ) -> List[Dict[str, Any]]:
        """Extract code patterns from repository."""
        if not self.github:
            return []
        
        try:
            # If org is set and repo_name doesn't contain '/', assume it's in the org
            if self.org and '/' not in repo_name:
                try:
                    repo = self.org.get_repo(repo_name)
                except:
                    # Fallback to direct access if org repo fails
                    repo = self.github.get_repo(repo_name)
            else:
                # Try as owner/repo format or just repo name
                repo = self.github.get_repo(repo_name)
            contents = repo.get_contents("")
            
            patterns = []
            # Simplified pattern extraction
            # In production, would use AST parsing or code analysis tools
            
            return patterns
        except Exception as e:
            print(f"Error extracting patterns: {e}")
            return []
    
    async def get_repository_list(self) -> List[str]:
        """Get list of repositories in organization."""
        if not self.org:
            return []
        
        try:
            repos = self.org.get_repos()
            return [repo.name for repo in repos]
        except Exception as e:
            print(f"Error fetching repos: {e}")
            return []
    
    async def get_branches(
        self,
        repo_name: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get branches from a repository or all repositories."""
        if not self.github:
            return []
        
        try:
            branches = []
            
            if repo_name:
                # Get branches from specific repo
                repo = None
                # If org is set and repo_name doesn't contain '/', assume it's in the org
                if self.org and '/' not in repo_name:
                    try:
                        repo = self.org.get_repo(repo_name)
                    except GithubException as e:
                        if e.status == 404:
                            try:
                                repo = self.github.get_repo(repo_name)
                            except GithubException:
                                if settings.github_org:
                                    try:
                                        repo = self.github.get_repo(f"{settings.github_org}/{repo_name}")
                                    except GithubException:
                                        repo = None
                        else:
                            raise
                
                if not repo:
                    try:
                        repo = self.github.get_repo(repo_name)
                    except GithubException:
                        if settings.github_org:
                            try:
                                repo = self.github.get_repo(f"{settings.github_org}/{repo_name}")
                            except GithubException:
                                return []
                        else:
                            return []
                
                if not repo:
                    return []
                
                repo_branches = repo.get_branches()
                for branch in repo_branches[:limit]:
                    branches.append({
                        "name": branch.name,
                        "sha": branch.commit.sha,
                        "protected": branch.protected,
                        "repo": repo_name
                    })
            else:
                # Get branches from all repos in org
                if self.org:
                    repos = self.org.get_repos()
                    for repo in repos[:10]:  # Limit to first 10 repos
                        repo_branches = repo.get_branches()
                        for branch in repo_branches[:20]:  # Limit branches per repo
                            branches.append({
                                "name": branch.name,
                                "sha": branch.commit.sha,
                                "protected": branch.protected,
                                "repo": repo.name
                            })
                            if len(branches) >= limit:
                                break
                        if len(branches) >= limit:
                            break
            
            return branches
        except Exception as e:
            print(f"Error fetching branches: {e}")
            return []


# Global instance
github_integration = GitHubIntegration()



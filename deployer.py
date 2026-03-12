import subprocess
import os
from config import DEPLOY_BASE, BUILD_REQUIRED

NVM_PREFIX = 'export NVM_DIR="$HOME/.nvm" && [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"'


def run_command(command: str, cwd: str):
    """Run a shell command and yield output lines in real time."""
    proc = subprocess.Popen(
        command,
        shell=True,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        executable="/bin/bash",
        text=True,
    )
    for line in iter(proc.stdout.readline, ""):
        yield line.rstrip()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed (exit {proc.returncode}): {command}")


def deploy(app_name: str, pr_number: str = None, branch: str = None):
    """
    Deploy a microservice locally. Yields log lines as strings.
    Steps:
      1. git pull master  OR  git fetch PR and checkout branch
      2. Read .nvmrc → nvm use <version>
      3. npm ci
      4. npm run build  (only for apps in BUILD_REQUIRED)
      5. pm2 restart <app_name>
    """
    app_path = os.path.join(DEPLOY_BASE, app_name)
    needs_build = app_name in BUILD_REQUIRED

    if not os.path.isdir(app_path):
        yield f"❌ App directory not found: `{app_path}`"
        return

    yield f"🚀 Deploying **{app_name}** from `{app_path}`"

    try:
        # Step 1: Git pull / PR checkout
        if pr_number and branch:
            yield f"🔀 Fetching PR #{pr_number} → branch `{branch}`..."
            for line in run_command(
                f"git fetch origin pull/{pr_number}/head:{branch} && git checkout {branch}",
                cwd=app_path,
            ):
                yield f"   {line}"
        else:
            yield "📡 Pulling latest `master`..."
            for line in run_command(
                "git checkout master && git pull origin master",
                cwd=app_path,
            ):
                yield f"   {line}"

        # Step 2: Read .nvmrc
        nvmrc_path = os.path.join(app_path, ".nvmrc")
        node_version = open(nvmrc_path).read().strip() if os.path.exists(nvmrc_path) else "lts/*"
        yield f"🔍 Node version: `{node_version}`"

        # Step 3: nvm install + npm ci
        yield "📥 Running `npm ci`..."
        for line in run_command(
            f"{NVM_PREFIX} && nvm install {node_version} && nvm use {node_version} && npm ci",
            cwd=app_path,
        ):
            yield f"   {line}"

        # Step 4: npm run build (if required)
        if needs_build:
            yield "🔨 Running `npm run build`..."
            for line in run_command(
                f"{NVM_PREFIX} && nvm use {node_version} && npm run build",
                cwd=app_path,
            ):
                yield f"   {line}"

        # Step 5: pm2 restart
        yield f"🔄 Running `pm2 restart {app_name}`..."
        for line in run_command(f"{NVM_PREFIX} && pm2 restart {app_name}", cwd=app_path):
            yield f"   {line}"

        yield f"✅ **{app_name}** deployed successfully!"

    except Exception as e:
        yield f"❌ Deploy failed: {e}"


import os

DEPLOY_BASE = os.getenv("DEPLOY_BASE", "/var/www")

# Apps that require `npm run build` before pm2 restart
BUILD_REQUIRED = {"xolabot", "router"}


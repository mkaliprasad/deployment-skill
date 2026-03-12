module.exports = {
  apps: [
    {
      name: "deployment-skill",
      script: "uvicorn",
      args: "main:app --host 0.0.0.0 --port 8000",
      cwd: "/var/www/deployment-skill",
      interpreter: "python3",
      env: {
        DEPLOY_BASE: "/var/www",
      },
      watch: false,
      autorestart: true,
    },
  ],
};

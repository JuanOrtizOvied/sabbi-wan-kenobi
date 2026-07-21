module.exports = {
  apps: [
    {
      name: "sabbi-wan-kenobi-web",
      script: "server.js",
      instances: "max",
      exec_mode: "cluster",
      env: {
        PORT: 3000,
        NODE_ENV: "production",
      },
    },
  ],
};

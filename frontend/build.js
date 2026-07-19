const fs = require('fs');
const path = require('path');

const srcPath = path.join(__dirname, 'index.html');
const distDir = path.join(__dirname, 'dist');
const distPath = path.join(distDir, 'index.html');

try {
  // Read index.html
  let html = fs.readFileSync(srcPath, 'utf8');

  // Fetch target backend URL from environment variables, default to localhost if not specified
  const backendUrl = process.env.BACKEND_URL || 'http://localhost:8000';

  // Replace all occurrences of the placeholder with the environment variable
  html = html.replace(/INSERT_BACKEND_URL_HERE/g, backendUrl);

  // Ensure dist directory exists
  if (!fs.existsSync(distDir)) {
    fs.mkdirSync(distDir, { recursive: true });
  }

  // Write to dist/index.html
  fs.writeFileSync(distPath, html);
  console.log(`Successfully built frontend to 'dist/index.html' with backend URL: ${backendUrl}`);
} catch (error) {
  console.error('Failed to run frontend build process:', error);
  process.exit(1);
}

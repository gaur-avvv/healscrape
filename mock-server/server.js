const express = require('express');
const app = express();
const PORT = 3000;

app.get('/health', (req, res) => {
  res.json({ status: 'ok' });
});

app.get('/', (req, res) => {
  const isRedesign = req.query.redesign === 'true';
  const productName = 'Ultra Wireless Headphones';
  const price = '199.99';

  let html = '';

  if (isRedesign) {
    html = `
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>${productName} - Redesigned</title>
  <style>
    body { font-family: Arial, sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }
    .main-layout-root { max-width: 900px; margin: 0 auto; background: #fff; padding: 40px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
    .crypto-retail-wrapper-v2 { display: flex; gap: 30px; align-items: flex-start; }
    .crypto-retail-wrapper-v2 img { width: 300px; height: 300px; object-fit: cover; border-radius: 8px; }
    .product-info { flex: 1; }
    .badge { display: inline-block; background: #ff6b6b; color: #fff; padding: 4px 12px; border-radius: 4px; font-size: 12px; font-weight: bold; margin-bottom: 12px; }
    h1 { margin: 0 0 16px; font-size: 28px; }
    .new-healed-price-node { font-size: 32px; font-weight: bold; color: #2d3436; }
    .new-healed-price-node::before { content: '$'; font-size: 20px; vertical-align: super; margin-right: 2px; }
  </style>
</head>
<body>
  <div class="main-layout-root">
    <div class="crypto-retail-wrapper-v2">
      <img src="https://via.placeholder.com/300x300/333/fff?text=Headphones" alt="${productName}">
      <div class="product-info">
        <span class="badge">Redesigned</span>
        <h1>${productName}</h1>
        <div class="new-healed-price-node">${price}</div>
      </div>
    </div>
  </div>
</body>
</html>`;
  } else {
    html = `
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>${productName}</title>
  <style>
    body { font-family: Georgia, serif; background: #e8e8e8; margin: 0; padding: 20px; }
    .product-container { max-width: 800px; margin: 0 auto; background: #fff; padding: 30px; border: 1px solid #ccc; }
    .item-title { font-size: 24px; font-weight: bold; margin-bottom: 10px; }
    .price-box { font-size: 28px; color: #000; margin-top: 15px; }
    .old-price-selector { font-size: 16px; color: #888; text-decoration: line-through; margin-right: 10px; }
  </style>
</head>
<body>
  <div class="product-container">
    <div class="item-title">${productName}</div>
    <div class="price-box">
      <span class="old-price-selector">$249.99</span>
      $${price}
    </div>
  </div>
</body>
</html>`;
  }

  res.send(html);
});

app.listen(PORT, () => {
  console.log(`Mock server running on http://localhost:${PORT}`);
});

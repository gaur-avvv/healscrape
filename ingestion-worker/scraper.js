const puppeteer = require('puppeteer');

async function executeScraperNode(config) {
  const { targetUrl, activeSelector, fieldKey, validateNumeric } = config;
  let browser = null;

  try {
    if (process.env.BRIGHT_DATA_WS) {
      browser = await puppeteer.connect({
        browserWSEndpoint: process.env.BRIGHT_DATA_WS
      });
    } else {
      browser = await puppeteer.launch({
        headless: 'new'
      });
    }

    const page = await browser.newPage();
    await page.goto(targetUrl, { waitUntil: 'networkidle2' });

    let extractedValue = await page.$eval(activeSelector, el => el.textContent?.trim() || '');

    if (extractedValue === null || extractedValue === undefined || extractedValue === '') {
      throw new Error('Extracted value is null or empty');
    }

    if (validateNumeric && fieldKey === 'price') {
      const numericValue = parseFloat(extractedValue.replace(/[^0-9.]/g, ''));
      if (isNaN(numericValue)) {
        throw new Error(`Non-numeric value extracted for price field: ${extractedValue}`);
      }
      extractedValue = numericValue.toString();
    }

    return {
      status: 'SUCCESS',
      selector: activeSelector,
      value: extractedValue
    };

  } catch (error) {
    const healResponse = await fetch('http://localhost:8000/api/heal', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        brokenSelector: activeSelector,
        htmlSnippet: browser ? await getPageHtmlSnippet(browser, targetUrl) : ''
      })
    });

    const healResult = await healResponse.json();

    if (healResult.updatedSelector) {
      return {
        status: 'HEALED_MUTATION_SAVED',
        selector: healResult.updatedSelector,
        originalSelector: activeSelector,
        value: healResult.extractedValue || null
      };
    }

    return {
      status: 'ERROR',
      error: error.message
    };

  } finally {
    if (browser && !process.env.BRIGHT_DATA_WS) {
      await browser.close();
    }
  }
}

async function getPageHtmlSnippet(browser, url) {
  try {
    const page = await browser.newPage();
    await page.goto(url, { waitUntil: 'domcontentloaded' });
    const html = await page.content();
    await page.close();
    return html.substring(0, 10000);
  } catch (e) {
    return '';
  }
}

module.exports = { executeScraperNode };

const { Client } = require('pg');
const { executeScraperNode } = require('./scraper');

const client = new Client({
  connectionString: process.env.DATABASE_URL
});

async function runOrchestrator() {
  await client.connect();

  const targetsResult = await client.query(`
    SELECT id, target_url, active_selector, field_key, validate_numeric
    FROM scraper_registry
    WHERE active = true
  `);

  for (const target of targetsResult.rows) {
    const config = {
      targetUrl: target.target_url,
      activeSelector: target.active_selector,
      fieldKey: target.field_key,
      validateNumeric: target.validate_numeric
    };

    const result = await executeScraperNode(config);

    if (result.status === 'SUCCESS') {
      console.log(`[SUCCESS] Target ${target.id}: ${result.value}`);
    } else if (result.status === 'HEALED_MUTATION_SAVED') {
      await client.query(`
        UPDATE scraper_registry
        SET active_selector = $1, updated_at = NOW()
        WHERE id = $2
      `, [result.selector, target.id]);

      await client.query(`
        INSERT INTO healing_audit_logs (scraper_registry_id, original_selector, healed_selector, healed_at)
        VALUES ($1, $2, $3, NOW())
      `, [target.id, result.originalSelector, result.selector]);

      console.log(`[HEALED] Target ${target.id}: selector updated from ${result.originalSelector} to ${result.selector}`);
    } else {
      console.error(`[ERROR] Target ${target.id}: ${result.error}`);
    }
  }

  await client.end();
}

runOrchestrator().catch(err => {
  console.error('Orchestrator failed:', err);
  process.exit(1);
});

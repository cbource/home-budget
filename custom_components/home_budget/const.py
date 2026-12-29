"""Constants for Home Budget."""

DOMAIN = "home_budget"
CONF_OWNER = "owner_user_id"
STORAGE_KEY = "home_budget"
REGISTRY_KEY = "home_budget_budgets"
STORAGE_VERSION = 1
URL_BASE = "/home_budget_static"
CARD_FILE = "home-budget-card.js"
VERSION = "0.15.0"
HISTORY_KEY = "home_budget_history"
CONF_COUNTRY = "country"
CONF_TAX_MODE = "tax_mode"
CONF_SUBDIVISION = "subdivision"
CONF_SAVINGS_TAX = "savings_tax_percent"
CONF_GAINS_TAX = "gains_tax_percent"
CONF_AI_ENTITY = "ai_task_entity"
CONF_NOTIFY = "notify_service"
LOCAL_AI_PLATFORMS = ("ollama",)  # anything else needs the owner's confirmation
CONF_AI_CONSENT = "ai_external_consent"  # the non-local entity the owner confirmed

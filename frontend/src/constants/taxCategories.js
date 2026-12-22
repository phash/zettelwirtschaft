// Steuerkategorien, identisch zu TAX_CATEGORY_LABELS im Backend
// (services/tax_export_service.py) — ein Backend-Test prüft die Übereinstimmung.
export const taxCategories = [
  { value: 'Werbungskosten', label: 'Werbungskosten' },
  { value: 'Sonderausgaben', label: 'Sonderausgaben' },
  { value: 'Aussergewoehnliche_Belastungen', label: 'Außergewöhnliche Belastungen' },
  { value: 'Handwerkerleistungen', label: 'Handwerkerleistungen' },
  { value: 'Haushaltsnahe_Dienstleistungen', label: 'Haushaltsnahe Dienstleistungen' },
  { value: 'Vorsorgeaufwendungen', label: 'Vorsorgeaufwendungen' },
  { value: 'Kinderbetreuung', label: 'Kinderbetreuung' },
  { value: 'Spenden', label: 'Spenden' },
  { value: 'Energetische_Sanierung', label: 'Energetische Sanierung' },
  { value: 'Vermietung', label: 'Vermietung (Ausgaben)' },
  { value: 'Betriebsausgaben', label: 'Betriebsausgaben' },
  { value: 'Einkuenfte', label: 'Einkünfte (Lohn, Rente)' },
  { value: 'Kapitalertraege', label: 'Kapitalerträge' },
  { value: 'Keine', label: 'Sonstige steuerrelevante Belege' },
]

export const taxCategoryLabels = Object.fromEntries(taxCategories.map((c) => [c.value, c.label]))

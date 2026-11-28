const groupKeys = {
  hardware: "search:hardware",
  software: "search:software",
  results: "search:results",
  named: "search:namedProducts",
  endpoint: "search:scopeNames.endpoint",
  office: "search:scopeNames.office",
  accounting: "search:scopeNames.accounting",
  vpn: "search:scopeNames.vpn",
  mail: "search:scopeNames.mail",
  cad: "search:scopeNames.cad",
  meetings: "search:scopeNames.meetings",
  remote: "search:scopeNames.remote",
  signature: "search:scopeNames.signature",
  backup: "search:scopeNames.backup",
  laser_printer: "search:scopeNames.laser_printer",
  operating_systems: "search:scopeNames.operating_systems",
  linux_os: "search:scopeNames.linux_os",
  databases: "search:scopeNames.databases",
  virtualization: "search:scopeNames.virtualization",
  vulnerability_scanning: "search:scopeNames.vulnerability_scanning",
} as const

export function groupLabelKey(label: string) {
  return Object.hasOwn(groupKeys, label) ? groupKeys[label as keyof typeof groupKeys] : undefined
}

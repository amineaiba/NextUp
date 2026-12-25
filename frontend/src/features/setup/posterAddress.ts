/** The address in the QR code. Clients open it to join. */
export function getClientAddress(businessId: string): string {
  return `${location.origin}/b/${businessId}`
}

const PRIVATE_IPV4 = /^(0|10|127|169\.254|192\.168|172\.(1[6-9]|2\d|3[01]))\.[\d.]+$/
const PRIVATE_IPV6 = /^\[(::1?\]|f[cd]|fe[89ab])/

/** Only this computer or this network can open it, so a client's phone cannot. */
export function isPrivateHost(hostname: string): boolean {
  return (
    PRIVATE_IPV4.test(hostname) ||
    PRIVATE_IPV6.test(hostname) ||
    /\.(local|localhost|internal|lan)$/.test(hostname) ||
    // A name without a dot, like localhost or the name of a computer.
    !/[.:]/.test(hostname)
  )
}

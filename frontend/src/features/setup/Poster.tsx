import { QrCode } from './QrCode'

const LONG_NAME = 28

/**
 * The A4 sheet. Every size is a part of its width (1cqw is 2.1 mm on paper),
 * so the screen shows what the printer makes.
 */
export function Poster({ businessName, address }: { businessName: string; address: string }) {
  const nameSize = [...businessName].length > LONG_NAME ? 'text-[6cqw]' : 'text-[9cqw]'
  return (
    <article aria-label="The poster" className="@container w-full bg-paper">
      {/* Shorter than A4 on paper, so rounding never makes a second page. */}
      <div className="flex aspect-[210/297] flex-col items-center justify-center px-[8cqw] text-center print:aspect-[210/290]">
        <h2 className={`${nameSize} leading-tight font-strong text-balance`}>{businessName}</h2>
        <p className="mt-[2cqw] text-[5cqw] leading-tight">Scan to join the line</p>
        <div className="my-[2cqw] w-[70cqw]">
          <QrCode text={address} label={`QR code to ${address}`} />
        </div>
        <p className="text-[2.6cqw] leading-snug">{address.replace(/^https?:\/\//, '')}</p>
      </div>
    </article>
  )
}

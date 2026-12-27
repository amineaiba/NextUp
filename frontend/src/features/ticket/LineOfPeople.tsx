import { type CSSProperties, useState } from 'react'

const MOST_MARKS = 24
// 25 marks of 6px with 5px between them fit in the narrowest phone.
const SLOT = { '--slot': '11px' }
const AHEAD = 'h-10 w-1.5 bg-edge'
const SELF = 'h-16 w-1.5 bg-ink'

/** One mark for each person ahead, then the client. The sentence above says the same. */
export function LineOfPeople({ ahead }: { ahead: number }) {
  const count = Math.min(ahead, MOST_MARKS)
  const [line, setLine] = useState({ count, gone: 0 })
  if (line.count !== count) setLine({ count, gone: Math.max(0, line.count - count) })

  return (
    <div
      // A new key plays the move again.
      key={count}
      aria-hidden="true"
      style={{ ...SLOT, '--gone': line.gone } as CSSProperties}
      className="relative flex animate-move-up items-end gap-[5px] rtl:[--slot:-11px]"
    >
      <div className="absolute end-full bottom-0 flex animate-fade-away gap-[5px] pe-[5px]">
        <Marks count={line.gone} />
      </div>
      <Marks count={count} />
      <span className={SELF} />
    </div>
  )
}

function Marks({ count }: { count: number }) {
  return Array.from({ length: count }, (_, index) => <span key={index} className={AHEAD} />)
}

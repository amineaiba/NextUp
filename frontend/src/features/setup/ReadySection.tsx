import { Link } from 'react-router'
import { ButtonLink } from '../../ui/Button'

const LINK = 'inline-flex min-h-11 items-center underline underline-offset-4'

/** What to do once there is a service with a counter. */
export function ReadySection({ businessId }: { businessId: string }) {
  return (
    <section>
      <h2 className="text-title font-strong">Ready for clients</h2>
      <p className="mt-2 mb-5">
        Clients scan the code on the poster to join. Then you open the line and call them.
      </p>
      <ButtonLink to="/setup/poster">Print the poster</ButtonLink>
      <ul className="mt-3 space-y-2">
        <li>
          <Link to="/work" className={LINK}>
            Go to the line
          </Link>
        </li>
        <li>
          <a href={`/tv/${businessId}`} target="_blank" rel="noreferrer" className={LINK}>
            Open the TV display in a new tab
          </a>
        </li>
      </ul>
    </section>
  )
}

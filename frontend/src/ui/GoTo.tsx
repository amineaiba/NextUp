import { Navigate } from 'react-router'
import { LoadingPage } from './MessagePage'

/** Leave for another screen. Back does not return here. */
export function GoTo({ to }: { to: string }) {
  return (
    <>
      <LoadingPage />
      <Navigate replace to={to} />
    </>
  )
}

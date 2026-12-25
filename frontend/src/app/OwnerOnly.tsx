import { Outlet } from 'react-router'
import { useAccount } from '../api/session'
import { GoTo } from '../ui/GoTo'

export function OwnerOnly() {
  return useAccount().role === 'owner' ? <Outlet /> : <GoTo to="/work" />
}

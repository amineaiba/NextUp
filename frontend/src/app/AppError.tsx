import { LoadProblemPage } from '../ui/MessagePage'

/** The last net: a screen that could not be downloaded, or that crashed. */
export function AppError() {
  return <LoadProblemPage onRetry={() => location.reload()} />
}

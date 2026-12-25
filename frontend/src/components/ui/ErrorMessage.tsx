import { AlertCircle } from 'lucide-react';

interface ErrorMessageProps {
  message?: string;
  retry?: () => void;
}

export default function ErrorMessage({
  message = 'Failed to load data. The backend may be unavailable.',
  retry,
}: ErrorMessageProps) {
  return (
    <div className="flex flex-col items-center justify-center min-h-[200px] gap-4">
      <div className="flex items-center gap-2 text-red-400">
        <AlertCircle className="h-5 w-5" />
        <span className="text-sm">{message}</span>
      </div>
      {retry && (
        <button
          onClick={retry}
          className="btn-secondary text-sm"
        >
          Try again
        </button>
      )}
    </div>
  );
}

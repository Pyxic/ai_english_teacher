import type { InputHTMLAttributes } from 'react';

import { Input } from '@/components/ui/Input';
import { Label } from '@/components/ui/Label';

type TextInputProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
};

export function TextInput({ className, id, label, ...props }: TextInputProps) {
  const inputId = id ?? label.toLowerCase().replace(/\s+/g, '-');

  return (
    <div className="grid gap-2">
      <Label htmlFor={inputId}>{label}</Label>
      <Input className={className} id={inputId} {...props} />
    </div>
  );
}

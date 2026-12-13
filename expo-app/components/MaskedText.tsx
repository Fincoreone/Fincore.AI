import React from 'react';
import { Text, TextProps } from 'react-native';
import { useSecurity } from '../contexts/SecurityContext';
import { usePreferences } from '../contexts/PreferencesContext';
import { formatCurrency } from '../lib/format';

interface MaskedTextProps extends TextProps {
  children: React.ReactNode;
  sensitive?: boolean;
}

export function MaskedText({ children, sensitive = true, style, ...props }: MaskedTextProps) {
  const { prefs } = useSecurity();

  if (sensitive && prefs.hideBalances) {
    const text = typeof children === 'string' ? children : String(children);
    const masked = text.replace(/[\d.,]+/g, '••••');
    return <Text style={style} {...props}>{masked}</Text>;
  }

  return <Text style={style} {...props}>{children}</Text>;
}

export function MaskedAmount({ amount, style, ...props }: { amount: string | number } & TextProps) {
  const { prefs } = useSecurity();
  // Subscribe here so a currency change updates the amount, not the whole screen
  const { prefs: { currency } } = usePreferences();

  if (prefs.hideBalances) {
    return <Text style={style} {...props}>••••</Text>;
  }

  const formatted = typeof amount === 'number' ? formatCurrency(amount, currency) : amount;
  return <Text style={style} {...props}>{formatted}</Text>;
}

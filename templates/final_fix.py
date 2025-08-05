# Read the file
with open('upload.html', 'r', encoding='utf-8') as f:
    content = f.read()

# First, remove the savePotwierdzenieEmail function completely
lines = content.split('\n')

# Remove lines 972-1002 (savePotwierdzenieEmail function)
lines = lines[:971] + lines[1003:]

# Now fix the handlePotwierdzenieChange function (should be around line 970)
for i, line in enumerate(lines):
    if 'function handlePotwierdzenieChange()' in line and len(line) > 100:
        # This is the compressed function, replace it with properly formatted one
        indent = '        '
        new_lines = [
            indent + 'function handlePotwierdzenieChange() {',
            indent + '    const checkbox = document.getElementById(potwierdzenieCheckbox);',
            indent + '    const emailContainer = document.getElementById(potwierdzenieEmailContainer);',
            indent + '    const emailInput = document.getElementById(potwierdzenieEmail);',
            indent + '    ',
            indent + '    if (checkbox.checked) {',
            indent + '        emailContainer.style.display = block;',
            indent + '        setTimeout(() => emailInput.focus(), 100);',
            indent + '    } else {',
            indent + '        emailContainer.style.display = none;',
            indent + '        emailInput.value = ;',
            indent + '    }',
            indent + '}'
        ]
        
        # Replace the single compressed line with multiple properly formatted lines
        lines = lines[:i] + new_lines + lines[i+1:]
        break

# Write back
with open('upload.html', 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))

print('Successfully fixed upload.html')

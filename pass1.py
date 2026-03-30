import sys
import opcode_table
import json 

DIRECTIVES = {"START", "END", "BYTE", "WORD", "RESB", "RESW"}
COMMENT_PREFIX = "."

def pass1(input_file, intermediate_file):
    symtab = {}  # Symbol Table
    locctr = 0  # Location Counter
    start_address = None
    program_name = ""
    program_length = 0
    start_encountered = False
    intermediate_lines = []

    try:
        with open(input_file, "r") as src, open(intermediate_file, "w") as intmdt:
            for line in src:
                line = line.rstrip("\n")
                if not line or line.startswith(COMMENT_PREFIX):
                    continue  # Ignore comments and empty lines

                label = line[0:9].strip()
                opcode = line[11:19].strip()
                operand = line[21:38].strip()
                
                if opcode == "START":
                    if start_encountered:
                        print("Error: Multiple START directives found.")
                        sys.exit(1)
                    try:
                        if not operand:
                            operand = "0"  # Default to address 0 if no operand is given
                        start_address = int(operand, 16)
                        locctr = start_address
                        program_name = label
                        start_encountered = True
                    except ValueError:
                        print(f"Error: Invalid START address '{operand}'")
                        sys.exit(1)
                    intermediate_lines.append(f"{locctr:04X} {label:10} {opcode:10} {operand}")
                    continue  # Do not increment LOCCTR for START

                if not start_encountered:
                    print("Error: Missing START directive.")
                    sys.exit(1)

                if label:
                    if label in symtab:
                        print(f"Error: Duplicate label '{label}'")
                        sys.exit(1)
                    symtab[label] = locctr

                intermediate_lines.append(f"{locctr:04X} {label:10} {opcode:10} {operand}")

                if opcode in opcode_table.OPCODE_TABLE:
                    locctr += 3
                elif opcode in DIRECTIVES:
                    if opcode == "WORD":
                        locctr += 3
                    elif opcode == "RESB":
                        locctr += int(operand)
                    elif opcode == "RESW":
                        locctr += int(operand) * 3
                    elif opcode == "BYTE":
                        if operand.startswith("C'") and operand.endswith("'"):
                            locctr += len(operand) - 3
                        elif operand.startswith("X'") and operand.endswith("'"):
                            locctr += (len(operand) - 3) // 2
                        else:
                            print(f"Error: Invalid BYTE operand '{operand}'")
                            sys.exit(1)
                    elif opcode == "END":
                        break
                else:
                    print(f"Error: Unknown opcode '{opcode}'")
                    sys.exit(1)

        # Now check if all indexed operands exist in SYMTAB
        for line in intermediate_lines:
            parts = line.split()
            if len(parts) >= 4 and ",X" in parts[3]:
                base_operand = parts[3].replace(",X", "")
                if base_operand not in symtab:
                    print(f"Error: Undefined symbol '{base_operand}' in indexed addressing.")
                    sys.exit(1)

        program_length = locctr - start_address if start_address is not None else 0
        
        print("\nPass 1 completed: Symbol Table generated.")
        print("SYMTAB:")
        for label, addr in symtab.items():
            print(f"{label.ljust(10)} {hex(addr).upper()[2:]}H")
        print(f"\nProgram Name: {program_name}")
        print(f"Start Address: {start_address:04X}")
        print(f"Program Length: {program_length:04X}H\n")

        # Write intermediate file after validation
        with open(intermediate_file, "w") as intmdt:
            for line in intermediate_lines:
                intmdt.write(line + "\n")
        
        with open("metadata.json", "w") as meta_file:
            json.dump({"symtab": symtab, "start_address": start_address, "program_length": program_length, "program_name": program_name}, meta_file)

        return symtab, start_address, program_length, program_name

    except Exception as e:
        print(f"Critical Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: pass1 source.asm intermediate.mdt")
        sys.exit(1)

    source_file = sys.argv[1]
    intermediate_file = sys.argv[2]

    try:
        symbol_table, start_address, program_length, program_name = pass1(source_file, intermediate_file)
    except SystemExit:
        sys.exit(1)  # Ensure script terminates properly
    except Exception as e:
        print(f"Unexpected Error: {e}")
        sys.exit(1)








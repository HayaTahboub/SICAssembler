import opcode_table
import sys
import json

def pass2(intermediate_file, obj_file, lst_file, symtab, start_address, program_length, program_name):
    errors = []  # Store errors for reporting
    with open(intermediate_file, "r") as intmdt, open(obj_file, "w") as obj, open(lst_file, "w") as lst:
        # Header record for the object file
        header_record = f"H^{program_name:<6}^{int(start_address):06X}^{int(program_length):06X}"
        obj.write(f"{header_record}\n")

        # Initializing variables for object and listing records
        text_records = []
        current_text_record = []
        current_text_start = None
        previous_locctr = None

        for line in intmdt:
            parts = line.strip().split(maxsplit=4)  # Preserve spacing for correct column positions
            if len(parts) < 2:
                continue

            locctr = parts[0]  # Location counter
            label = ""
            opcode = ""
            operand = ""

            # Extract fields properly based on the fixed format
            if len(parts) == 2:
                opcode = parts[1]
            elif len(parts) == 3:
                opcode, operand = parts[1], parts[2]
            elif len(parts) == 4:
                label, opcode, operand = parts[1], parts[2], parts[3]
            elif len(parts) == 5:
                label, opcode, operand = parts[1], parts[2], parts[3]

            obj_code = ""

            # Process Opcode Instructions
            if opcode in opcode_table.OPCODE_TABLE:
                obj_code = opcode_table.OPCODE_TABLE[opcode]
                indexed = False

                # Handle indexed addressing
                if operand.endswith(",X"):
                    operand = operand[:-2]
                    indexed = True

                # Convert operand to object code address
                if operand in symtab:
                    address = int(symtab[operand])  # Read address as decimal
                    if indexed:
                        address |= 0x8000  # Set the highest bit for indexed addressing
                    obj_code += f"{address:04X}"  # Convert address to hex
                elif operand:
                    errors.append(f"Warning: Undefined symbol '{operand}', using 0000")
                    obj_code += "0000"
                else:
                    errors.append(f"Warning: Missing operand at LOCCTR {locctr}, using 0000")
                    obj_code += "0000"

            # Process WORD directive (3 bytes)
            elif opcode == "WORD":
                obj_code = f"{int(operand):06X}"

            # Process BYTE directive
            elif opcode == "BYTE":
                if operand.startswith("C'") and operand.endswith("'"):
                    obj_code = ''.join(f"{ord(c):02X}" for c in operand[2:-1])
                elif operand.startswith("X'") and operand.endswith("'"):
                    obj_code = operand[2:-1]
                else:
                    errors.append(f"Warning: Invalid BYTE operand at LOCCTR {locctr}, using 00")
                    obj_code = "00"

            # Handle gap due to RESW or RESB (non-code instructions)
            elif opcode in ["RESW", "RESB"]:
                size = int(operand)
                locctr_gap = size * (3 if opcode == "RESW" else 1)
                if previous_locctr:
                    gap = int(locctr, 16) - int(previous_locctr, 16)
                    if gap > locctr_gap or len(current_text_record) >= 10:
                        text_records.append(f"T^{int(current_text_start, 16):06X}^{len(''.join(current_text_record)) // 2:02X}^{'^'.join(current_text_record)}")
                        current_text_record = []
                        current_text_start = locctr

            # Add object code to the text record
            if obj_code:
                if current_text_start is None:
                    current_text_start = locctr
                current_text_record.append(obj_code)

            # Write to listing file with correct column formatting
            lst.write(f"{locctr:<6} {label:<8} {opcode:<10} {operand:<10} {obj_code}\n")
            previous_locctr = locctr

        # If there are remaining text records, write them
        if current_text_record:
            text_records.append(f"T^{int(current_text_start, 16):06X}^{len(''.join(current_text_record)) // 2:02X}^{'^'.join(current_text_record)}")

        # Write text records to the object file
        for record in text_records:
            obj.write(f"{record}\n")

        # Write the end record
        end_record = f"E^{int(start_address):06X}"
        obj.write(f"{end_record}\n")

        print("Pass 2 completed: Object code and listing file generated.")

    # Report all errors
    if errors:
        print("\nErrors Found During Pass 2:")
        for error in errors:
            print(error)



if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: pass2 intermediate.mdt output.obj")
        sys.exit(1)

    intermediate_file = sys.argv[1]
    obj_file = sys.argv[2]
    lst_file = "output.lst"

    try:
        with open("metadata.json", "r") as meta_file:
            metadata = json.load(meta_file)
            symbol_table = metadata["symtab"]
            start_address = metadata["start_address"]
            program_length = metadata["program_length"]
            program_name = metadata["program_name"]
    except FileNotFoundError:
        print("Error: metadata.json not found. Run Pass 1 first.")
        sys.exit(1)

    try:
        if symbol_table:
            pass2(intermediate_file, obj_file, lst_file, symbol_table, start_address, program_length, program_name)
    except ValueError as e:
        print(e)
import mido
from tabulate import tabulate

def analyze_midi(file_path):
    mid = mido.MidiFile(file_path)
    report_data = []

    print(f"Memproses file: {file_path}")
    print(f"Durasi: {mid.length:.2f} detik\n")

    for i, track in enumerate(mid.tracks):
        note_count = 0
        instruments = set()
        
        for msg in track:
            if msg.type == 'note_on':
                note_count += 1
            if msg.type == 'program_change':
                instruments.add(msg.program)
        
        report_data.append([i, track.name, note_count, list(instruments)])

    headers = ["Track ID", "Track Name", "Total Notes", "Instrument IDs"]
    print(tabulate(report_data, headers=headers, tablefmt="grid"))

if __name__ == "__main__":
    analyze_midi('example.mid')
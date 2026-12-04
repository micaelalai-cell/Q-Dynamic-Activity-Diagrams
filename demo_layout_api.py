"""Demo for provisional layout API; does not edit the input JSON file."""
import argparse
import json
from pathlib import Path
from layout_api import auto_layout


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=Path("api_example.json"))
    parser.add_argument("--output",type=Path,default=Path("api_layout_result.json"))
    parser.add_argument("--mode",choices=("fast","balanced","quality"),default="balanced")
    args=parser.parse_args()
    if args.input.resolve()==args.output.resolve():
        parser.error("Input and output paths must differ")
    graph=json.loads(args.input.read_text(encoding="utf-8-sig"))
    result=auto_layout(graph,mode=args.mode)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Layout status:",result["layoutStatus"])
    print("Nodes:",len(result["nodes"]),"Edges:",len(result["edges"]),"Lanes:",len(result["lanes"]))
    print("Metrics:",result["layoutMetrics"])
    print("Saved:",args.output)

if __name__=="__main__":
    main()

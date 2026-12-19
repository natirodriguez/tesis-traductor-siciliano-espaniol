from project_module_loader import load_project_module

GraphRetriever = load_project_module("11_graph_retriever.py").GraphRetriever

def main():
    # 1. Instanciamos el retriever
    retriever = GraphRetriever()
    
    # 2. Definimos una prueba rápida
    # Usamos una palabra que existe en el corpus local
    termino_prueba = "Chiù scuru 'i menzannotti un pò fari"
    #termino_prueba = "Cu nesci, arrinesci"
    retriever.mostrar_pasos_normalizacion(termino_prueba)
    print(f"--- Consultando grafo por: {termino_prueba} ---")
    
    # 3. Ejecutamos la búsqueda (usando la key definida en queries.py)
    resultado = retriever.ejecutar_busqueda("buscar_modismo", termino_prueba)
    
    # 4. Mostramos el resultado
    if resultado:
        for item in resultado:
            print(f"Palabra: {item['Termino']}")
            print(f"Traducción: {item['Traduccion']}")
            if 'Relacionados' in item:
                print(f"Palabras relacionadas en proverbios: {item['Relacionados']}")
            else:
                print("Palabras relacionadas en proverbios: []")
            print("---")
    else:
        print("No se encontraron resultados o hubo un error.")
    
    # 5. Cerramos la conexión correctamente
    retriever.close()

if __name__ == "__main__":
    main()